import json
import logging
import re
from decimal import Decimal
from pathlib import Path

from aicore.errors import ProviderError
from aicore.llm.base import LLMClient, Message, ToolSpec
from aicore.observability.usage import UsageTracker
from pydantic import ValidationError

from app.services.catalog_search import KNOWN_BRANDS, SPORTS, normalized, sport
from app.services.conversation import Conversation, Turn

SYSTEM = (Path(__file__).resolve().parents[1] / "prompts" / "chat_system.md").read_text(encoding="utf-8")
RESOLVE = ToolSpec("resolve_turn", "Xác định ý định và thông tin khách vừa cung cấp.", Turn.model_json_schema())
logger = logging.getLogger(__name__)
EXPLICIT_SIZE = re.compile(r"\b(?:size|cỡ)\s*(?:eu\s*)?(\d{2,3}(?:[.,]\d{1,2})?)(?!\d)", re.IGNORECASE)
BUDGET = re.compile(
    r"(?:\b(?:dưới|tối đa|ngân sách|tầm|không quá|trong khoảng)\s*(?:là\s*)?)"
    r"(\d{1,3}(?:[.,]\d{3})+|\d+(?:[.,]\d+)?)\s*(triệu|tr|k|nghìn|ngàn|đồng|vnd|₫)?\s*(\d{1,3})?",
    re.IGNORECASE,
)
MULTIPLIERS = {"triệu": 1_000_000, "tr": 1_000_000, "k": 1000, "nghìn": 1000, "ngàn": 1000}
SPORT_TERMS = set(SPORTS) | set(SPORTS.values()) | {"pickleball"}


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
    match = BUDGET.search(message)
    if match and not any(phrase in words for phrase in ("bo ngan sach", "bo qua ngan sach", "khong gioi han")):
        number, unit, remainder = match.groups()
        unit = unit.lower() if unit else None
        separators = number.count(".") + number.count(",")
        if (separators > 1 or unit not in MULTIPLIERS) and re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", number):
            number = number.replace(".", "").replace(",", "")
        if unit in MULTIPLIERS:
            total = Decimal(number.replace(",", ".")) * MULTIPLIERS[unit]
            if remainder and unit in {"triệu", "tr"} and number.isdigit():
                total += int(remainder) * 10 ** (6 - len(remainder))
        elif number.isdigit() and int(number) >= 1000:
            total = int(number)
        else:
            total = 0
        if 0 < total <= 1_000_000_000:
            patch["max_price"] = int(total)
    return plan.model_copy(update={"filters": plan.filters.model_copy(update=patch)})
