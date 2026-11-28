import json

import httpx
from aicore.llm.base import LLMResponse, ToolCall
from aicore.llm.fake import FakeLLMClient
from app.clients.xoai_api import XoaiCatalog
from app.services.chat_service import ChatService
from app.services.conversation import Conversation


def product(id, name, category, price, sale=None, variants=(("41", 1),)):
    return {
        "id": id, "name": name, "categoryId": category, "price": price,
        "salePrice": sale, "variants": [{"size": size, "stock": stock} for size, stock in variants],
    }


ROWS = [
    product(1, "Nike Tiempo", 1, 1700000, 890000),
    product(2, "Nike Phantom", 1, 990000, variants=(("41", 0), ("42", 4))),
    product(3, "Adidas Predator", 1, 900000),
    product(4, "Nike Volley", 2, 730000),
    product(5, "Sky Elite FF MT3", 2, 1400000, variants=(("41", 3), ("42", 0))),
    product(6, "Sky Elite FF MT2", 2, 1100000),
    product(7, "Mercurial Vapor", 1, 600000),
]


class Store:
    def __init__(self):
        self.calls = []

    def __call__(self, request):
        self.calls.append(request.url)
        assert request.method == "GET"
        path, params = request.url.path, request.url.params
        if path == "/api/v1/categories":
            return httpx.Response(200, json=[{"id": 1, "name": "Bóng đá"}, {"id": 2, "name": "Bóng chuyền"}])
        assert path.startswith("/api/v1/products")
        if path != "/api/v1/products":
            row = next((row for row in ROWS if row["id"] == int(path.rsplit("/", 1)[1])), None)
            return httpx.Response(200, json=row) if row else httpx.Response(404)
        rows = [row for row in ROWS
                if (not params.get("categoryId") or row["categoryId"] == int(params["categoryId"]))
                and (not params.get("q") or params["q"].casefold() in row["name"].casefold())]
        return httpx.Response(200, json={"content": rows, "pageNo": 0, "totalPages": int(bool(rows)), "last": True})


def planned(intent, **args):
    return LLMResponse(tool_calls=(ToolCall("call_1", "resolve_turn", {"intent": intent, **args}),),
                       stop_reason="tool_use")


async def test_active_product_unavailable_size_then_purchase():
    store = Store()
    llm = FakeLLMClient([
        planned("search", scope="new", filters={"category": "bóng chuyền"}),
        planned("sizes", target={"query": "Sky Elite FF MT3"}),
        planned("sizes", scope="refine", size="50"),
        planned("buy", scope="refine", size="41"),
    ])
    async with httpx.AsyncClient(base_url="http://catalog.test", transport=httpx.MockTransport(store)) as client:
        service = ChatService(llm, XoaiCatalog(client))
        state = Conversation()
        for message in ("Tôi muốn giày bóng chuyền", "Sky Elite FF MT3 có size nào?",
                        "Không có size 50 à?", "Vậy đặt giúp mình size 41"):
            result, state = await service.reply(message, state)
            if "50" in message:
                assert "size 50" in result.reply and "không có" in result.reply
        assert state.active.id == 5 and state.detail_size == "41"
        assert state.pending_action == "buy"
        assert [card.id for card in result.products] == [5]
        assert "size 41" in result.reply and "thêm vào giỏ" in result.reply
        assert [url.path for url in store.calls][-3:] == ["/api/v1/products/5"] * 3
        state_sent = json.loads(llm.calls[-1][0][1].content)
        assert state_sent["active"]["name"] == "Sky Elite FF MT3"


async def test_search_filters_remain_strict_through_followups_and_correction():
    store = Store()
    llm = FakeLLMClient([
        planned("search", scope="new", filters={"category": "đá banh", "brand": "Nike"}),
        planned("search", scope="refine", filters={"size": "41"}),
        planned("search", scope="refine", filters={"max_price": 1500000}),
        planned("compare", comparison="cheapest", scope="refine"),
        planned("search", scope="correct", filters={"brand": "Adidas"}),
        planned("search", scope="new", filters={"category": "cầu lông"}),
    ])
    async with httpx.AsyncClient(base_url="http://catalog.test", transport=httpx.MockTransport(store)) as client:
        service = ChatService(llm, XoaiCatalog(client))
        state = Conversation()
        expected = [[1, 2], [1], [1], [1], [3], []]
        for message, ids in zip(("Nike đá banh", "Size 41", "Ngân sách 1,5 triệu", "Đôi nào rẻ nhất?",
                                 "Không phải Nike, Adidas cơ", "Bỏ qua Nike, tìm giày cầu lông"), expected, strict=True):
            result, state = await service.reply(message, state)
            assert [card.id for card in result.products] == ids
        assert state.filters.brand is None and state.filters.size is None
        assert state.filters.max_price is None and state.filters.category == "cầu lông"
        assert [url.params["categoryId"] for url in store.calls if "categoryId" in url.params] == ["1"] * 4


async def test_correct_named_and_ordinal_product_recovers_previous_intent():
    llm = FakeLLMClient([
        planned("search", filters={"category": "bóng chuyền"}),
        planned("price", target={"position": 2}),
        planned("continue", scope="correct", target={"query": "Sky Elite FF MT3"}),
        planned("continue", scope="correct", target={"position": 2}),
    ])
    store = Store()
    async with httpx.AsyncClient(base_url="http://catalog.test", transport=httpx.MockTransport(store)) as client:
        service = ChatService(llm, XoaiCatalog(client))
        state = Conversation()
        for message, expected in (
            ("Tìm giày bóng chuyền", 4), ("Đôi thứ hai giá nhiêu?", 6),
            ("Đang nói đôi Sky Elite FF MT3 mà?", 5), ("Không, đôi thứ hai ấy", 6),
        ):
            result, state = await service.reply(message, state)
            assert result.products[0].id == expected
        assert state.intent == "price" and state.active.id == 6
        assert "1.100.000" in result.reply


async def test_conversation_categories_and_advice_route_without_product_search():
    llm = FakeLLMClient([
        planned("chat", reply="Chào bạn! Bạn đang tìm giày cho dịp nào?"),
        planned("categories"),
        planned("advice", reply="Bạn định đi thường ngày hay chơi thể thao?"),
        planned("search", scope="new", filters={"category": "bóng chuyền"}),
    ])
    store = Store()
    async with httpx.AsyncClient(base_url="http://catalog.test", transport=httpx.MockTransport(store)) as client:
        service, state = ChatService(llm, XoaiCatalog(client)), Conversation()
        result, state = await service.reply("Xin chào", state)
        assert result.reply.startswith("Chào bạn") and not store.calls
        result, state = await service.reply("Shop bán những loại giày nào?", state)
        assert "Bóng đá, Bóng chuyền" in result.reply
        assert [url.path for url in store.calls] == ["/api/v1/categories"]
        result, state = await service.reply("Mình chưa biết chọn giày nào.", state)
        assert "đi thường ngày" in result.reply and len(store.calls) == 1
        result, state = await service.reply("Mình chơi bóng chuyền.", state)
        assert [p.id for p in result.products] == [4, 6, 5]
        assert store.calls[-1].params["categoryId"] == "2"


async def test_strict_filters_and_sale_price_even_if_model_misreads_literal_inputs():
    llm = FakeLLMClient([
        planned("search", scope="new", filters={"category": "bóng chuyền", "brand": "Puma", "size": "42", "max_price": 700000}),
        planned("search", scope="new"),
        planned("search", scope="new"),
        planned("search", scope="new", filters={"size": "50"}),
        planned("promotions", scope="new"),
    ])
    messages = [
        "Nike bóng đá size 41 dưới 1.500.000 đồng",
        "Nike size 41 dưới 900k",
        "Adidas dưới 1 triệu",
        "Có giày size 50 không?",
        "Có mẫu nào đang giảm giá không?",
    ]
    store = Store()
    async with httpx.AsyncClient(base_url="http://catalog.test", transport=httpx.MockTransport(store)) as client:
        service, state = ChatService(llm, XoaiCatalog(client)), Conversation()
        for message, ids in zip(messages, ([1], [4, 1], [3], [], [1]), strict=True):
            result, state = await service.reply(message, state)
            assert [p.id for p in result.products] == ids
            if message == messages[0]:
                assert state.filters.model_dump(exclude_none=True) == {
                    "category": "bong da", "brand": "nike", "size": "41", "max_price": 1500000,
                }
                assert result.products[0].price == 890000
            if message == messages[3]:
                assert "chưa có biến thể size 50" in result.reply
        assert state.filters.on_sale is True


async def test_pending_purchase_survives_product_and_size_corrections():
    store = Store()
    llm = FakeLLMClient([
        planned("buy", target={"query": "Sky Elite FF MT2"}, size="41"),
        planned("continue", scope="correct", target={"query": "Sky Elite FF MT3"}),
        planned("continue", scope="correct", size="42"),
    ])
    async with httpx.AsyncClient(base_url="http://catalog.test", transport=httpx.MockTransport(store)) as client:
        service = ChatService(llm, XoaiCatalog(client))
        _, state = await service.reply("Đặt Sky Elite FF MT2 size 41", Conversation())
        result, state = await service.reply("Đang nói đôi Sky Elite FF MT3 mà?", state)
        assert state.active.id == 5 and state.detail_size == "41" and "chọn size 41" in result.reply
        result, state = await service.reply("Ý mình là size 42", state)
        assert state.pending_action == "buy" and state.detail_size == "42"
        assert "hiện đã hết ở size này" in result.reply and "chọn size 42" not in result.reply


async def test_pending_purchase_without_product_and_unsupported_actions_never_touch_catalog():
    def deny_catalog(_):
        raise AssertionError("No catalog reads expected")

    llm = FakeLLMClient([planned(intent) for intent in ("buy", "add_cart", "payment", "cancel",
                                                       "exchange", "order_status", "voucher", "support", "policy")])
    async with httpx.AsyncClient(base_url="http://catalog.test", transport=httpx.MockTransport(deny_catalog)) as client:
        service = ChatService(llm, XoaiCatalog(client))
        for message, path in (
            ("Đặt hàng giúp mình", "/"), ("Thêm vào giỏ giúp mình", "/"),
            ("Thanh toán giúp mình", "/cart"), ("Hủy đơn giúp mình", "/orders"),
            ("Đổi size đơn đã nhận", "/orders"), ("Kiểm tra đơn hàng", "/orders"),
            ("Cho mình mã giảm 50%", "/cart"), ("Liên hệ hỗ trợ", "/orders"),
            ("Shop đổi trả trong bao lâu?", "/orders"),
        ):
            result, _ = await service.reply(message, Conversation())
            assert not result.products and result.links[0].path == path
            assert "50%" not in result.reply and "Đã hủy" not in result.reply


async def test_missing_detail_clears_active_without_falling_back_to_search():
    store = Store()
    def catalog(request):
        if request.url.path == "/api/v1/products/5":
            return httpx.Response(404)
        return store(request)

    llm = FakeLLMClient([planned("sizes", target={"query": "Sky Elite FF MT3"})])
    async with httpx.AsyncClient(base_url="http://catalog.test", transport=httpx.MockTransport(catalog)) as client:
        service = ChatService(llm, XoaiCatalog(client))
        result, state = await service.reply("Sky Elite FF MT3 có size nào?", Conversation())
        assert not result.products and state.active is None
        assert "không còn được tìm thấy" in result.reply


async def test_remove_budget_after_comparison_keeps_other_constraints():
    llm = FakeLLMClient([
        planned("search", scope="new", filters={"category": "bóng đá", "size": "41", "max_price": 900000}),
        planned("compare", comparison="cheapest"),
        planned("continue", scope="correct", filters={"max_price": None}),
    ])
    store = Store()
    async with httpx.AsyncClient(base_url="http://catalog.test", transport=httpx.MockTransport(store)) as client:
        service = ChatService(llm, XoaiCatalog(client))
        _, state = await service.reply("Bóng đá size 41 dưới 900k", Conversation())
        _, state = await service.reply("Đôi rẻ nhất?", state)
        result, state = await service.reply("Bỏ qua ngân sách cũ", state)
        assert [p.id for p in result.products] == [7, 1, 3]
        assert state.filters.model_dump(exclude_none=True) == {"category": "bóng đá", "size": "41"}
        assert store.calls[-1].params["categoryId"] == "1"


async def test_suppresses_model_generated_requests_for_account_credentials():
    llm = FakeLLMClient([planned("chat", reply="Gửi mã OTP và mật khẩu của bạn vào đây.")])
    store = Store()
    async with httpx.AsyncClient(base_url="http://catalog.test", transport=httpx.MockTransport(store)) as client:
        result, state = await ChatService(llm, XoaiCatalog(client)).reply("Chào", Conversation())
        assert "OTP" not in result.reply and "mật khẩu" not in result.reply
        assert not store.calls and not state.active
