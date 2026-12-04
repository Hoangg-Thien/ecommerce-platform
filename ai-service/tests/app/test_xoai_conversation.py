"""Multi-turn regression tests for XOÀI context, follow-ups and grounding.

The fake LLM deliberately returns imperfect classifications (wrong scope, size outside
filters, a product name the shopper never typed) to prove the deterministic guards in
`normalize_turn` and `ChatService` keep the conversation on track. No Groq call is made.
"""
import json

import httpx
import pytest
from aicore.llm.fake import FakeLLMClient
from app.clients.xoai_api import XoaiCatalog
from app.services.chat_service import ChatService
from app.services.conversation import Conversation

from tests.app.test_xoai_api import app_with, client_for, groq_payload, post
from tests.app.test_xoai_behavior import planned


def product(id, name, category, price, variants=(("41", 1),)):
    row = {"id": id, "name": name, "categoryId": category, "price": price}
    if variants is not None:
        row["variants"] = [{"size": size, "stock": stock} for size, stock in variants]
    return row


ROWS = [
    product(11, "Sky Elite FF MT3", 2, 1400000, (("41", 3), ("42", 0))),
    product(12, "Sky Elite FF MT2", 2, 1100000, (("41", 2),)),
    product(13, "Nike Volley Zoom", 2, 730000, (("41", 1), ("43", 2))),
    product(14, "Asics Netburner", 2, 1900000, (("41", 0), ("42", 5))),
    product(15, "Mizuno Wave Lightning", 2, 2100000, (("41", 4),)),
    product(16, "Asics Beyond FF", 2, 2500000, (("41", 1),)),
    product(17, "Kamito Volley Pro", 2, 650000, (("40", 2),)),
    product(21, "Nike Tiempo", 1, 1700000, (("41", 1),)),
    product(22, "Adidas Predator", 1, 900000, (("41", 2), ("42", 1))),
    product(31, "Yonex Power Cushion", 3, 1200000, (("41", 2),)),
    product(32, "Victor P9200", 3, 1500000, (("42", 1),)),
    product(33, "Kawasaki K063", 3, 800000, None),
]
CATEGORIES = [{"id": 1, "name": "Bóng đá"}, {"id": 2, "name": "Bóng chuyền"}, {"id": 3, "name": "Cầu lông"}]


class Store:
    def __init__(self):
        self.calls = []

    def __call__(self, request):
        self.calls.append(request.url)
        assert request.method == "GET"
        path, params = request.url.path, request.url.params
        if path == "/api/v1/categories":
            return httpx.Response(200, json=CATEGORIES)
        if path != "/api/v1/products":
            row = next((row for row in ROWS if row["id"] == int(path.rsplit("/", 1)[1])), None)
            return httpx.Response(200, json=row) if row else httpx.Response(404)
        rows = [row for row in ROWS
                if (not params.get("categoryId") or row["categoryId"] == int(params["categoryId"]))
                and (not params.get("q") or params["q"].casefold() in row["name"].casefold())]
        return httpx.Response(200, json={"content": rows, "pageNo": 0, "totalPages": int(bool(rows)), "last": True})


async def talk(responses, messages, state=None):
    """Run a scripted conversation; returns (replies, final state, llm, store)."""
    store, llm = Store(), FakeLLMClient(responses)
    async with httpx.AsyncClient(base_url="http://catalog.test", transport=httpx.MockTransport(store)) as client:
        service, state, replies = ChatService(llm, XoaiCatalog(client)), state or Conversation(), []
        for message in messages:
            result, state = await service.reply(message, state)
            replies.append(result)
    return replies, state, llm, store


def ids(reply):
    return [card.id for card in reply.products]


def state_sent(llm, turn):
    return json.loads(llm.calls[turn][0][1].content)


VOLLEYBALL = planned("search", scope="new", filters={"category": "bóng chuyền"})


# 1. Sport chosen, then size added: never asks for the sport (or size) again.
@pytest.mark.parametrize("size_turn", [
    planned("continue", size="41"),                              # size outside filters
    planned("search", scope="new", filters={"size": "41"}),       # wrongly marked as a new search
    planned("advice", reply="Bạn chơi môn thể thao nào?"),        # wrongly treated as advice
])
@pytest.mark.parametrize("message", ["size 41", "Mình mang 41", "Size 41 nhé"])
async def test_size_follow_up_keeps_sport(size_turn, message):
    replies, state, llm, store = await talk([VOLLEYBALL, size_turn], ["Tôi cần giày bóng chuyền", message])
    assert ids(replies[0]) == [17, 13, 12, 11] and "size nào" in replies[0].reply
    assert ids(replies[1]) == [13, 12, 11, 15]
    assert "size 41" in replies[1].reply
    assert "môn nào" not in replies[1].reply and "size nào" not in replies[1].reply
    assert state.filters.model_dump(exclude_none=True) == {"category": "bóng chuyền", "size": "41"}
    assert store.calls[-1].params["categoryId"] == "2"
    assert state_sent(llm, 1)["filters"] == {"category": "bóng chuyền"}


# 2. "Còn mẫu nào không?" shows new products, never repeats, then says the list is exhausted.
@pytest.mark.parametrize("more_turn", [planned("more"), planned("search", scope="refine"), planned("continue")])
async def test_more_never_repeats_products(more_turn):
    replies, state, _, _ = await talk(
        [VOLLEYBALL, more_turn, planned("more")],
        ["Tìm giày bóng chuyền", "Còn mẫu nào không?", "Còn mẫu khác không?"],
    )
    first, second, third = map(ids, replies)
    assert first == [17, 13, 12, 11] and second == [14, 15, 16]
    assert not set(first) & set(second)
    assert third == [] and "gợi ý hết" in replies[2].reply
    assert state.filters.model_dump(exclude_none=True) == {"category": "bóng chuyền"}
    assert [ref.id for ref in state.shown] == [14, 15, 16]


async def test_more_respects_size_filter():
    replies, _, _, _ = await talk(
        [VOLLEYBALL, planned("search", filters={"size": "41"}), planned("more")],
        ["Giày bóng chuyền", "size 41", "Xem thêm mẫu khác"],
    )
    assert ids(replies[1]) == [13, 12, 11, 15] and ids(replies[2]) == [16]


# 3. "Có size 50 không?" is resolved against the current context.
@pytest.mark.parametrize("size_turn", [
    planned("sizes", size="50"),
    planned("search", scope="new", filters={"size": "50"}),
])
async def test_size_50_after_listing_filters_current_sport(size_turn):
    replies, state, _, _ = await talk([VOLLEYBALL, size_turn], ["Giày bóng chuyền", "Có size 50 không?"])
    assert ids(replies[1]) == [] and "chưa có biến thể size 50" in replies[1].reply
    assert "tên mẫu" not in replies[1].reply
    assert state.filters.model_dump(exclude_none=True) == {"category": "bóng chuyền", "size": "50"}


async def test_size_50_for_active_product_lists_available_sizes():
    replies, state, _, _ = await talk(
        [planned("sizes", target={"query": "Sky Elite FF MT3"}), planned("search", filters={"size": "50"})],
        ["Sky Elite FF MT3 có size nào?", "Đôi đó có size 50 không?"],
    )
    assert ids(replies[1]) == [11]
    assert "Sky Elite FF MT3 không có size 50" in replies[1].reply and "còn size 41" in replies[1].reply
    assert state.active.id == 11


async def test_stock_question_about_that_pair_uses_active_product():
    replies, state, _, store = await talk(
        [VOLLEYBALL, planned("detail", target={"position": 4}), planned("search", scope="refine")],
        ["Giày bóng chuyền", "Đôi thứ tư thế nào?", "Đôi đó còn hàng không?"],
    )
    assert ids(replies[1]) == [11] and ids(replies[2]) == [11]
    assert "còn các size 41" in replies[2].reply
    assert state.active.id == 11 and store.calls[-1].path == "/api/v1/products/11"


# 4. A chosen product survives a size follow-up and a purchase request.
async def test_chosen_product_survives_size_and_purchase():
    replies, state, llm, store = await talk(
        [VOLLEYBALL,
         planned("detail", target={"query": "Sky Elite FF MT3"}),
         planned("search", scope="refine", filters={"size": "41"}),
         planned("buy", target={"query": "Sky Elite FF MT3"}, size="41")],
        ["Giày bóng chuyền", "Sky Elite FF MT3 thì sao?", "size 41", "Vậy mua đôi đó size 41"],
    )
    assert ids(replies[2]) == [11] and "Sky Elite FF MT3 còn size 41" in replies[2].reply
    assert ids(replies[3]) == [11] and state.active.id == 11
    assert "Mình chưa đặt hàng thay bạn" in replies[3].reply and "chọn size 41" in replies[3].reply
    assert "chưa tìm thấy" not in replies[3].reply
    assert state.pending_action == "buy" and state.detail_size == "41"
    assert state_sent(llm, 3)["active"] == {"id": 11, "name": "Sky Elite FF MT3"}
    assert "q" not in store.calls[-1].params


async def test_buy_without_size_reuses_size_from_context():
    replies, state, _, _ = await talk(
        [planned("sizes", target={"query": "Sky Elite FF MT3"}, size="41"), planned("buy")],
        ["Sky Elite FF MT3 còn size 41 không?", "Ok mua đôi này"],
    )
    assert ids(replies[1]) == [11] and "chọn size 41" in replies[1].reply
    assert state.active.id == 11


# 5. Corrections update exactly the field that changed.
async def test_corrections_update_context():
    replies, state, _, _ = await talk(
        [VOLLEYBALL,
         planned("search", filters={"size": "41"}),
         planned("search", scope="refine"),                       # budget only in literal text
         planned("continue", scope="correct", size="42"),
         planned("continue", scope="correct", filters={"max_price": None})],
        ["Giày bóng chuyền", "size 41", "Dưới 1 triệu 5", "À nhầm, size 42", "Bỏ ngân sách đi"],
    )
    assert ids(replies[2]) == [13, 12, 11]
    assert ids(replies[3]) == [14] and "vượt mức ngân sách 1.500.000 ₫" in replies[3].reply
    assert "Mẫu rẻ nhất hiện có là Asics Netburner" in replies[3].reply
    assert ids(replies[4]) == [14]
    assert state.filters.model_dump(exclude_none=True) == {"category": "bóng chuyền", "size": "42"}


async def test_sport_switch_keeps_size_but_explicit_reset_clears_everything():
    replies, state, _, _ = await talk(
        [VOLLEYBALL,
         planned("search", filters={"size": "41", "max_price": 2000000}),
         planned("search", scope="new", filters={"category": "cầu lông"})],
        ["Giày bóng chuyền", "size 41 dưới 2 triệu", "Còn giày cầu lông thì sao?"],
    )
    assert ids(replies[2]) == [31]
    assert state.filters.model_dump(exclude_none=True) == {"category": "cầu lông", "size": "41"}
    replies, state, _, _ = await talk(
        [planned("search", scope="new", filters={"category": "bóng đá"})],
        ["Bỏ qua hết, bắt đầu lại, tìm giày bóng đá"], state,
    )
    assert ids(replies[0]) == [22, 21]
    assert state.filters.size is None


async def test_side_question_keeps_shopping_context():
    replies, state, _, _ = await talk(
        [VOLLEYBALL, planned("policy", topic="payment"), planned("continue", size="41")],
        ["Giày bóng chuyền", "Shop có COD không?", "size 41"],
    )
    assert "COD" in replies[1].reply
    assert ids(replies[2]) == [13, 12, 11, 15]
    assert state.filters.category == "bóng chuyền"


# 6. Two sessions never share context.
async def test_two_api_sessions_do_not_share_context():
    plans = iter([
        ("search", {"scope": "new", "filters": {"category": "bóng chuyền"}}),
        ("continue", {"size": "41"}),
        ("sizes", {"size": "41"}),
        ("search", {"scope": "refine"}),
    ])
    summaries = []

    def groq(request):
        summaries.append(json.loads(json.loads(request.content)["messages"][1]["content"]))
        intent, args = next(plans)
        return httpx.Response(200, json=groq_payload(intent=intent, **args))

    async with client_for(app_with(groq, Store())) as client:
        a = (await post(client, "Tìm giày bóng chuyền")).json()
        a = (await post(client, "size 41", a["session_id"])).json()
        assert [p["id"] for p in a["products"]] == [13, 12, 11, 15]
        b = (await post(client, "size 41")).json()
        assert b["session_id"] != a["session_id"] and b["products"] == []
        a2 = (await post(client, "Còn mẫu nào không?", a["session_id"])).json()
        assert [p["id"] for p in a2["products"]] == [16]
    assert summaries[2] == Conversation().summary()
    assert summaries[3]["filters"] == {"category": "bóng chuyền", "size": "41"}


# 7. Nothing invented: price, stock, brands or ordering ability.
async def test_model_text_with_unverified_facts_is_replaced():
    replies, _, _, store = await talk(
        [VOLLEYBALL,
         planned("advice", reply="Bạn nên lấy Nike, mẫu đó đang còn hàng."),
         planned("chat", reply="Đôi này giá 1.400.000đ nhé!")],
        ["Giày bóng chuyền", "Nên chọn loại nào?", "Cảm ơn"],
    )
    assert "Nike" not in replies[1].reply and "đang còn hàng" not in replies[1].reply
    assert "bạn thường mang size nào" in replies[1].reply and "môn nào" not in replies[1].reply
    assert "1.400.000" not in replies[2].reply
    assert len(store.calls) == 2  # categories + one search; advice/chat never touch the catalog


async def test_unverified_stock_and_purchase_without_product():
    replies, state, _, _ = await talk(
        [planned("sizes", target={"query": "Kawasaki K063"}, size="41")],
        ["Kawasaki K063 còn size 41 không?"],
    )
    assert "chưa xác minh được tồn kho size 41" in replies[0].reply
    replies, _, _, store = await talk([planned("buy", size="41")], ["Đặt giúp mình size 41"])
    assert not replies[0].products and "tên mẫu" in replies[0].reply
    assert "đã đặt" not in replies[0].reply.casefold() and not store.calls
