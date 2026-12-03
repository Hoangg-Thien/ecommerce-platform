import json
import logging
import re
from decimal import Decimal
from pathlib import Path

from aicore.errors import ProviderError
from aicore.llm.base import LLMClient, Message, ToolSpec
from aicore.observability.usage import UsageTracker
from pydantic import ValidationError

from app.services.catalog_search import KNOWN_BRANDS, SPORTS, SearchFilters, normalized, sport
from app.services.conversation import ACTIONS, PRODUCT_INTENTS, Conversation, Turn

SYSTEM = (Path(__file__).resolve().parents[1] / "prompts" / "chat_system.md").read_text(encoding="utf-8")
RESOLVE = ToolSpec("resolve_turn", "Xác định ý định và thông tin khách vừa cung cấp.", Turn.model_json_schema())
logger = logging.getLogger(__name__)
EXPLICIT_SIZE = re.compile(r"\b(?:size|cỡ)\s*(?:eu\s*)?(\d{2,3}(?:[.,]\d{1,2})?)(?!\d)", re.IGNORECASE)
# An amount such as 1tr5, 1.5tr, 1,5 triệu, 1 triệu 5, 1 triệu rưỡi, 1500k or 1.500.000đ.
AMOUNT = re.compile(
    r"(?<![\w.,])(\d{1,3}(?:[.,]\d{3})+|\d+(?:[.,]\d+)?)\s*"
    r"(triệu|tr|k|nghìn|ngàn|đồng|đ|vnđ|vnd|₫)?(?![^\W\d_])\s*(rưỡi|\d{1,3}(?!\d))?",
    re.IGNORECASE,
)
MULTIPLIERS = {"triệu": 1_000_000, "tr": 1_000_000, "k": 1000, "nghìn": 1000, "ngàn": 1000}
# The keyword closest to the amount decides its meaning: an upper bound or a price to aim for.
MAX_PRICE_WORDS = {"duoi", "toi da", "khong qua", "ko qua", "vuot qua", "ngan sach", "re hon", "it hon", "nho hon"}
MAX_PRICE_SUFFIXES = ("tro xuong", "do lai", "tro lai")
TARGET_PRICE_WORDS = {"gia", "khoang", "tam", "quanh", "co", "muc", "chung", "tam gia"}
BUDGET_RESET = ("bo ngan sach", "bo qua ngan sach", "khong gioi han", "bo gia", "bo dieu kien gia",
                "bo muc gia", "bo tam gia", "gia nao cung duoc", "khong can ngan sach")
SPORT_TERMS = set(SPORTS) | set(SPORTS.values()) | {"pickleball"}
BARE_SIZE = re.compile(r"(?<![\d.,])(\d{2}(?:[.,]5)?)(?![\d.,]*\d)")
# Words that may surround a size without adding any other shopping condition.
SIZE_FILLERS = {
    "size", "co", "eu", "minh", "toi", "em", "anh", "chi", "ban", "shop", "oi", "mang", "di", "dung",
    "chan", "la", "thi", "sao", "khong", "ko", "k", "a", "ah", "nhe", "nhi", "vay", "the", "con", "hang",
    "duoc", "nham", "y", "sua", "lai", "doi", "thanh", "ok", "oke", "u", "uh", "nha", "voi", "cho", "nhung",
}
MORE_PHRASES = ("con mau nao", "con doi nao", "mau khac", "doi khac", "mau nao khac", "xem them", "goi y them",
                "them mau", "them vai mau", "con gi nua", "con nua khong", "mau nao nua", "doi nao nua")
ACTIVE_REFERENCES = ("doi do", "doi nay", "doi ay", "doi kia", "mau do", "mau nay", "mau ay", "doi vua roi",
                     "mau vua roi", "doi vua xem", "mau vua xem")
LISTING_INTENTS = {"search", "promotions", "more", "compare"}


async def resolve(llm: LLMClient, message: str, state: Conversation, timeout_s: float) -> Turn:
    messages = [
        Message("system", SYSTEM),
        Message("assistant", json.dumps(state.summary(), ensure_ascii=False, separators=(",", ":"))),
        Message("user", message),
    ]
    usage = UsageTracker()
    response = await llm.complete(messages, [RESOLVE], max_tokens=650, timeout_s=timeout_s, tool_choice=RESOLVE.name)
    usage.add(response.usage)
    logger.info("intent usage prompt=%d completion=%d elapsed_ms=%.0f",
                usage.input_tokens, usage.output_tokens, usage.latency_ms())
    if (response.stop_reason != "tool_use" or len(response.tool_calls) != 1
            or response.tool_calls[0].name != RESOLVE.name):
        raise ProviderError("Missing or invalid intent tool call")
    try:
        return Turn.model_validate(response.tool_calls[0].arguments)
    except ValidationError:
        raise ProviderError("Invalid intent tool arguments") from None


def explicit_constraints(message: str, plan: Turn) -> Turn:
    """Preserve literal sizes and upper bounds when the wording is unambiguous."""
    size = EXPLICIT_SIZE.findall(message)
    if len(size) == 1 and plan.intent in {"detail", "sizes", "price", "buy", "add_cart", "continue"}:
        return plan.model_copy(update={"size": size[0].replace(",", ".")})
    if plan.intent not in {"search", "promotions"}:
        return plan
    patch = {}
    words = f" {normalized(message)} "
    explicit_brands = [brand for brand in KNOWN_BRANDS if f" {brand} " in words]
    if len(explicit_brands) == 1 and not any(phrase in words for phrase in ("bo qua ", "khong can ", "khong nhat thiet ")):
        patch["brand"] = explicit_brands[0]
    explicit_sports = {sport(term) for term in SPORT_TERMS if f" {term} " in words}
    if len(explicit_sports) == 1 and not any(f" bo {term} " in words for term in SPORT_TERMS):
        mentioned = next(iter(explicit_sports))
        if plan.filters.category is None or sport(plan.filters.category) != mentioned:
            patch["category"] = mentioned
    if len(size) == 1 and not any(phrase in words for phrase in ("bo size", "khong can size", "bat ky size")):
        patch["size"] = size[0].replace(",", ".")
    if mentions(message, BUDGET_RESET):
        patch.update(max_price=None, target_price=None)
    elif budget := parse_budget(message):
        kind, amount = budget
        patch.update(max_price=amount if kind == "max" else None, target_price=amount if kind == "target" else None)
    return plan.model_copy(update={"filters": plan.filters.model_copy(update=patch)})


def amount_value(number: str, unit: str | None, remainder: str | None) -> int:
    unit = unit.lower() if unit else None
    separators = number.count(".") + number.count(",")
    if (separators > 1 or unit not in MULTIPLIERS) and re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", number):
        number = number.replace(".", "").replace(",", "")
    if unit in MULTIPLIERS:
        total = Decimal(number.replace(",", ".")) * MULTIPLIERS[unit]
        if remainder and unit in {"triệu", "tr"} and number.isdigit():
            total += (MULTIPLIERS[unit] // 2 if remainder.lower() == "rưỡi"
                      else int(remainder) * 10 ** (6 - len(remainder)))
        return int(total)
    return int(number) if number.isdigit() else 0


def parse_budget(message: str) -> tuple[str, int] | None:
    """Return ("max", amount) for "dưới 1tr5" or ("target", amount) for "giá/khoảng/tầm 1tr5"."""
    for match in AMOUNT.finditer(message):
        number, unit, remainder = match.groups()
        amount = amount_value(number, unit, remainder)
        if not 10_000 <= amount <= 1_000_000_000:
            continue
        before = normalized(message[:match.start()]).split()[-4:]
        kind = None
        for i in range(len(before) - 1, -1, -1):
            pair = " ".join(before[i - 1:i + 1]) if i else ""
            if pair in MAX_PRICE_WORDS or before[i] in MAX_PRICE_WORDS:
                kind = "max"
            elif pair in TARGET_PRICE_WORDS or before[i] in TARGET_PRICE_WORDS:
                kind = "target"
            if kind:
                break
        after = " ".join(normalized(message[match.end():]).split()[:2])
        if after in MAX_PRICE_SUFFIXES:
            kind = "max"
        if kind is None and unit:
            kind = "target"  # a bare amount with a money unit ("1500k có đôi nào?") names a price point
        if kind:
            return kind, amount
    return None


def size_only(message: str) -> str | None:
    """Return the size when the message adds nothing but a shoe size ("size 41", "có size 50 không?")."""
    sizes = EXPLICIT_SIZE.findall(message) or BARE_SIZE.findall(message)
    if len(sizes) != 1:
        return None
    rest = normalized(BARE_SIZE.sub(" ", EXPLICIT_SIZE.sub(" size ", message))).split()
    return sizes[0].replace(",", ".") if all(word in SIZE_FILLERS for word in rest) else None


def mentions(message: str, phrases: tuple[str, ...]) -> bool:
    words = f" {normalized(message)} "
    return any(f" {phrase} " in words for phrase in phrases)


def literal_conditions(message: str) -> dict:
    """Shopping conditions written literally in the message (brand, sport, size, budget)."""
    return explicit_constraints(message, Turn(intent="search")).filters.model_dump(exclude_none=True)


def normalize_turn(message: str, plan: Turn, state: Conversation) -> Turn:
    """Deterministic follow-up rules applied on top of the model's classification.

    They keep short follow-ups ("size 41", "còn mẫu nào không?", "đôi đó…") attached to the
    current conversation instead of restarting the search or dropping the product in focus.
    """
    if plan.intent in ACTIONS:
        return plan
    filters_changed = {key: value for key, value in plan.filters.model_dump(exclude_none=True).items()
                       if getattr(state.filters, key) != value}
    has_listing = bool(state.shown or state.seen) or state.intent in LISTING_INTENTS

    if (plan.intent == "more" or (
            has_listing and mentions(message, MORE_PHRASES) and not filters_changed
            and not literal_conditions(message) and not mentions(message, BUDGET_RESET)
            and not plan.target.query and not plan.target.position
            and plan.intent in {"search", "promotions", "continue", "chat", "advice"})):
        return Turn(intent="more")

    has_context = bool(state.intent or state.active or state.shown or state.pending_action
                       or state.filters.model_dump(exclude_none=True))
    size = size_only(message) if has_context else None
    if size:
        scope = "correct" if plan.scope == "correct" else "refine"
        if state.pending_action:
            return Turn(intent="continue", scope=scope, size=size)
        if state.active:
            return Turn(intent="sizes", scope=scope, size=size)
        return Turn(intent="search", scope=scope, filters=SearchFilters(size=size))

    if (state.active and mentions(message, ACTIVE_REFERENCES)
            and not plan.filters.category and not plan.filters.brand
            and (plan.intent in LISTING_INTENTS
                 or (plan.intent == "continue" and not state.pending_action
                     and state.intent not in PRODUCT_INTENTS))):
        size = plan.size or plan.filters.size
        return Turn(intent="sizes" if size else "detail", size=size)

    if (plan.intent == "sizes" and plan.size and not state.active and len(state.shown) > 1
            and not plan.target.query and not plan.target.position):
        return Turn(intent="search", filters=SearchFilters(size=plan.size))

    # A literal price ("giá 1tr5 có đôi nào", "bỏ ngân sách") always re-runs the search in the current
    # context, even when the model read it as a price question or a bare continuation.
    has_budget = bool(state.filters.max_price or state.filters.target_price)
    if ((parse_budget(message) or (has_budget and mentions(message, BUDGET_RESET)))
            and not plan.target.query and not plan.target.position and not mentions(message, ACTIVE_REFERENCES)
            and plan.intent in {"price", "detail", "sizes", "continue", "chat", "advice", "more", "compare"}):
        return Turn(intent="search", scope="correct" if plan.scope == "correct" else "refine", filters=plan.filters)

    if plan.intent == "advice" and (plan.filters.category or literal_conditions(message).get("category")):
        return plan.model_copy(update={"intent": "search", "reply": ""})
    return plan
