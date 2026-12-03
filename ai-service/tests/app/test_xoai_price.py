"""Price-condition regression tests: parsing, target price ranges, replies and context.

Uses the fake LLM only. Several turns deliberately return a classification that ignores the
price (search without filters, continue, price) to prove the deterministic rules apply it.
"""
import httpx
import pytest
from aicore.llm.fake import FakeLLMClient
from app.clients.xoai_api import XoaiCatalog
from app.services.chat_service import ChatService
from app.services.conversation import Conversation
from app.services.intent import parse_budget

from tests.app.test_xoai_behavior import planned


def product(id, name, category, price, sizes=("41",)):
    return {"id": id, "name": name, "categoryId": category, "price": price,
            "variants": [{"size": size, "stock": 2} for size in sizes]}


ROWS = [
    product(41, "Mizuno Morelia Neo", 1, 870000),
    product(42, "Nike Tiempo Club", 1, 890000),
    product(43, "Adidas Copa Pure", 1, 930000),
    product(44, "Puma Future Play", 1, 1100000),
    product(45, "Nike Phantom Academy", 1, 1350000),
    product(46, "Adidas Predator League", 1, 1450000),
    product(47, "Puma Ultra Match", 1, 1550000),
    product(48, "Nike Mercurial Pro", 1, 1750000),
    product(49, "Mizuno Alpha Elite", 1, 2200000),
    product(50, "Nike Zoom Elite", 1, 1500000, sizes=("42",)),
]
FOOTBALL = planned("search", scope="new", filters={"category": "đá banh", "size": "41"})
CHEAPEST_FOUR = [41, 42, 43, 44]


def store(request):
    path = request.url.path
    if path == "/api/v1/categories":
        return httpx.Response(200, json=[{"id": 1, "name": "Bóng đá"}])
    if path != "/api/v1/products":
        row = next((row for row in ROWS if row["id"] == int(path.rsplit("/", 1)[1])), None)
        return httpx.Response(200, json=row) if row else httpx.Response(404)
    return httpx.Response(200, json={"content": ROWS, "pageNo": 0, "totalPages": 1, "last": True})


async def talk(responses, messages):
    async with httpx.AsyncClient(base_url="http://catalog.test", transport=httpx.MockTransport(store)) as client:
        service, state, replies = ChatService(FakeLLMClient(responses), XoaiCatalog(client)), Conversation(), []
        for message in messages:
            result, state = await service.reply(message, state)
            replies.append(result)
    return replies, state


def ids(reply):
    return [card.id for card in reply.products]


@pytest.mark.parametrize(("message", "expected"), [
    ("giá 1 triệu 5 có đôi nào", ("target", 1500000)),
    ("giá 1.500.000đ có đôi nào", ("target", 1500000)),
    ("giá 1,5 triệu", ("target", 1500000)),
    ("giá 1.5 triệu có đôi nào", ("target", 1500000)),
    ("khoảng 1tr5", ("target", 1500000)),
    ("quanh 1.5tr", ("target", 1500000)),
    ("1 triệu rưỡi", ("target", 1500000)),
    ("1500k", ("target", 1500000)),
    ("tầm 1.500.000đ", ("target", 1500000)),
    ("mức 1.500.000 vnd", ("target", 1500000)),
    ("dưới 1 triệu 5", ("max", 1500000)),
    ("không quá 1.500.000 đồng", ("max", 1500000)),
    ("Ngân sách 1,5 triệu", ("max", 1500000)),
    ("tầm 1tr5 đổ lại", ("max", 1500000)),
    ("giá dưới 1 triệu", ("max", 1000000)),
    ("size 41", None),
    ("Có size 42.5 không?", None),
])
def test_parse_budget(message, expected):
    assert parse_budget(message) == expected


@pytest.mark.parametrize("price_turn", [
    planned("search", scope="refine"),                           # model missed the amount
    planned("continue"),                                         # bare continuation
    planned("price"),                                            # misread as a price question
    planned("search", filters={"max_price": 1500000}),           # misread as an upper bound
])
@pytest.mark.parametrize("message", ["giá 1 triệu 5 có đôi nào", "giá 1.500.000đ có đôi nào",
                                     "giá 1.5 triệu có đôi nào"])
async def test_target_price_changes_list_and_ranks_by_closeness(price_turn, message):
    replies, state = await talk([FOOTBALL, price_turn], ["đá banh size 41", message])
    assert ids(replies[0]) == CHEAPEST_FOUR
    assert ids(replies[1]) == [46, 47, 45, 48]  # 1.45M, 1.55M (tie → cheaper first), 1.35M, 1.75M
    reply = replies[1].reply
    assert reply.startswith("Trong tầm 1.500.000 ₫ (khoảng 1.200.000 ₫ – 1.800.000 ₫)")
    assert "mẫu bóng đá size 41" in reply and "giá thấp nhất" not in reply
    assert state.filters.model_dump(exclude_none=True) == {
        "category": "đá banh", "size": "41", "target_price": 1500000,
    }


async def test_upper_bound_reply_repeats_budget_without_cheapest_headline():
    replies, state = await talk([FOOTBALL, planned("search")], ["đá banh size 41", "dưới 1 triệu 5"])
    assert ids(replies[1]) == CHEAPEST_FOUR
    assert replies[1].reply.startswith("Dưới 1.500.000 ₫") and "giá thấp nhất" not in replies[1].reply
    assert state.filters.max_price == 1500000 and state.filters.target_price is None


@pytest.mark.parametrize(("message", "nearest"), [
    ("giá 3 triệu có đôi nào", (49, "Mizuno Alpha Elite (2.200.000 ₫)")),
    ("giá 600k có đôi nào", (41, "Mizuno Morelia Neo (870.000 ₫)")),
])
async def test_no_product_in_range_says_so_and_offers_nearest(message, nearest):
    replies, _ = await talk([FOOTBALL, planned("search")], ["đá banh size 41", message])
    reply = replies[1].reply
    assert reply.startswith("Mình chưa thấy mẫu bóng đá size 41 còn hàng trong tầm")
    assert nearest[1] in reply and "nới tầm giá" in reply
    assert ids(replies[1]) == [nearest[0]]  # one labelled suggestion, not the previous list


async def test_new_price_replaces_old_and_reset_clears_it():
    replies, state = await talk(
        [FOOTBALL, planned("search"), planned("search"), planned("search"), planned("continue")],
        ["đá banh size 41", "giá 1tr5 có đôi nào", "dưới 1 triệu thôi", "giá 2 triệu thì sao", "bỏ ngân sách đi"],
    )
    assert ids(replies[2]) == [41, 42, 43]
    assert ids(replies[3]) == [49, 48]  # 2.2M is 200k away, 1.75M is 250k away
    assert ids(replies[4]) == CHEAPEST_FOUR
    assert "giá thấp nhất" in replies[4].reply  # no budget → original ordering and wording
    assert state.filters.model_dump(exclude_none=True) == {"category": "đá banh", "size": "41"}


async def test_price_question_about_product_in_focus_is_not_a_search():
    replies, state = await talk(
        [FOOTBALL, planned("detail", target={"position": 1}), planned("price")],
        ["đá banh size 41", "Đôi đầu tiên thế nào?", "Đôi đó giá 1tr5 à?"],
    )
    assert ids(replies[2]) == [41] and "Giá hiện tại của Mizuno Morelia Neo là 870.000 ₫" in replies[2].reply
    assert state.filters.target_price is None
