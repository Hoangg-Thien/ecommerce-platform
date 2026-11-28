from dataclasses import replace
from uuid import uuid4

from aicore.context import RequestContext
from aicore.llm.base import LLMClient

from app.clients.xoai_api import Product, XoaiCatalog
from app.schemas.chat import ChatReply, ShopLink
from app.services.catalog_search import (
    SearchFilters,
    match_filters,
    normalized,
    product_name_matches,
    sport,
)
from app.services.conversation import (
    ACTIONS,
    PRODUCT_INTENTS,
    SHOPPING_INTENTS,
    Conversation,
    ProductRef,
    Turn,
)
from app.services.grounding import (
    browse_reply,
    compare_reply,
    general_reply,
    product_reply,
    respond,
)
from app.services.intent import explicit_constraints, resolve
from app.tools.catalog import catalog_tools


class ChatService:
    def __init__(self, llm: LLMClient, catalog: XoaiCatalog, timeout_s: float = 30):
        self.llm = llm
        self.tools = catalog_tools(catalog)
        self.timeout_s = timeout_s

    async def reply(self, message: str, previous: Conversation) -> tuple[ChatReply, Conversation]:
        plan = explicit_constraints(message, await resolve(self.llm, message, previous, self.timeout_s))
        if plan.intent == "continue" and plan.filters.model_fields_set:
            plan = plan.model_copy(update={"intent": "search"})
        switched_sport = (plan.intent in {"search", "promotions"} and previous.filters.category
                          and plan.filters.category
                          and sport(plan.filters.category) != sport(previous.filters.category)
                          and plan.scope != "correct")
        state = Conversation() if plan.scope == "new" or switched_sport else previous
        context = RequestContext(request_id=uuid4().hex)
        if plan.intent == "continue":
            intent = state.pending_intent or state.pending_action or state.intent or "detail"
            if (plan.target.query or plan.target.position) and intent not in PRODUCT_INTENTS:
                intent = "detail"
            if plan.size and (state.active or plan.target.query or plan.target.position) and intent not in ACTIONS:
                intent = "sizes"
            plan = plan.model_copy(update={"intent": intent})

        if plan.intent in PRODUCT_INTENTS:
            return await self._product_reply(plan, state, message, context)
        if plan.intent in {"search", "promotions"}:
            filters = SearchFilters.model_validate({
                **state.filters.model_dump(), **plan.filters.model_dump(exclude_unset=True),
            })
            if plan.intent == "promotions":
                filters = filters.model_copy(update={"on_sale": True})
            result = await self.tools.get("search_products")(filters.model_dump(), context)
            return browse_reply(result, filters, promotions=plan.intent == "promotions"), Conversation(
                intent=plan.intent, filters=filters, shown=tuple(map(ProductRef.from_product, result.products)),
            )
        if plan.intent == "compare":
            recent = await self._refresh_recent(state, context)
            return compare_reply(recent, plan, state.filters), replace(
                state, intent="compare", pending_action=None, pending_intent=None,
            )
        if plan.intent == "categories":
            categories = await self.tools.get("list_categories")({}, context)
            reply = ("Danh mục hiện có tại XOÀI gồm " + ", ".join(c.name for c in categories) + ". Bạn chơi môn nào?"
                     if categories else "Catalog XOÀI chưa có danh mục hiển thị.")
            return respond(reply), Conversation(intent="categories")
        if plan.intent == "chat" and state.intent in SHOPPING_INTENTS:
            return general_reply(plan), state
        return general_reply(plan), Conversation(intent=plan.intent)

    async def _refresh_recent(self, state: Conversation, context: RequestContext) -> list[Product]:
        products = []
        for ref in state.shown:
            product = await self.tools.get("get_product_detail")({"product_id": ref.id}, context)
            if product is not None:
                products.append(product)
        return list(match_filters(products, state.filters).products)

    async def _product_reply(self, plan: Turn, state: Conversation, message: str,
                             context: RequestContext) -> tuple[ChatReply, Conversation]:
        action = plan.intent if plan.intent in ACTIONS else None
        size = plan.size
        if not size:
            resolving_pending = state.pending_intent == plan.intent
            if plan.scope == "correct" or resolving_pending:
                size = state.detail_size
            if not size and action and not plan.target.query and not plan.target.position:
                size = state.detail_size or state.filters.size
        state = replace(state, intent=plan.intent, detail_size=size, pending_action=action, pending_intent=plan.intent)
        ref, choices, complete = await self._target(plan, state, message, context)
        if choices:
            return respond("Mình tìm được vài mẫu có tên gần nhau. Bạn muốn xem mẫu nào?", choices), replace(
                state, active=None, shown=tuple(map(ProductRef.from_product, choices)),
            )
        if ref is None:
            state = replace(state, active=None)
            if plan.target.query:
                text = ("Mình chưa tìm thấy mẫu theo tên bạn nêu. Bạn kiểm tra giúp mình tên trên trang sản phẩm nhé."
                        if complete else "Mình chưa quét hết danh mục. Bạn cho mình tên mẫu cụ thể hơn nhé.")
                return respond(text), state
            if plan.target.position:
                return respond("Vị trí đó không có trong danh sách vừa xem. Bạn cho mình tên mẫu nhé."), state
            if action:
                return respond(
                    "Bạn cho mình tên mẫu muốn mua để mình kiểm tra size và gửi đúng trang sản phẩm nhé.",
                    links=[ShopLink(label="Xem sản phẩm", path="/")],
                ), state
            return respond("Bạn cho mình tên mẫu hoặc vị trí trong danh sách vừa xem để mình kiểm tra nhé."), state
        product = await self.tools.get("get_product_detail")({"product_id": ref.id}, context)
        if product is None:
            return respond("Mẫu này hiện không còn được tìm thấy trong catalog. Bạn muốn xem mẫu khác không?"), replace(
                state, active=None, shown=tuple(item for item in state.shown if item.id != ref.id),
            )
        return product_reply(product, plan.intent, size), replace(
            state, active=ProductRef.from_product(product), pending_intent=None,
        )

    async def _target(self, plan: Turn, state: Conversation, message: str,
                      context: RequestContext) -> tuple[ProductRef | None, list[Product], bool]:
        if plan.target.query:
            query = plan.target.query
            if not normalized(query) or not product_name_matches(message, query):
                return None, [], True
            known = {ref.id: ref for ref in (*state.shown, state.active) if ref
                     and normalized(ref.name) == normalized(query)}
            if len(known) == 1:
                return next(iter(known.values())), [], True
            choices, complete = await self.tools.get("find_products_by_name")({"query": query}, context)
            if len(choices) == 1 and complete:
                return ProductRef.from_product(choices[0]), [], True
            return None, choices, complete
        if plan.target.position:
            index = plan.target.position - 1
            return (state.shown[index] if index < len(state.shown) else None), [], True
        return state.active or (state.shown[0] if len(state.shown) == 1 else None), [], True
