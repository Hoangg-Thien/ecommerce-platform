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
from app.services.intent import explicit_constraints, mentions, normalize_turn, resolve
from app.tools.catalog import catalog_tools

# A sport switch keeps the shopper's shoe size unless they explicitly ask to start over.
RESET_PHRASES = ("bo qua", "bat dau lai", "lam lai", "tim lai tu dau", "xoa het", "bo het")


class ChatService:
    def __init__(self, llm: LLMClient, catalog: XoaiCatalog, timeout_s: float = 30):
        self.llm = llm
        self.tools = catalog_tools(catalog)
        self.timeout_s = timeout_s

    async def reply(self, message: str, previous: Conversation) -> tuple[ChatReply, Conversation]:
        plan = await resolve(self.llm, message, previous, self.timeout_s)
        plan = normalize_turn(message, plan, previous)
        if plan.intent == "continue" and plan.filters.model_fields_set:
            plan = plan.model_copy(update={"intent": "search"})
        plan = explicit_constraints(message, plan)
        if plan.target.query and not product_name_matches(message, plan.target.query):
            # A name the shopper did not write is never trusted; fall back to the product in focus.
            plan = plan.model_copy(update={"target": plan.target.model_copy(update={"query": None})})
        sport_changed = bool(plan.intent in {"search", "promotions"} and previous.filters.category
                             and plan.filters.category
                             and sport(plan.filters.category) != sport(previous.filters.category))
        switched_sport = sport_changed and plan.scope != "correct"
        state = previous
        if plan.scope == "new" or switched_sport:
            keep_size = (sport_changed and previous.filters.size and "size" not in plan.filters.model_fields_set
                         and not mentions(message, RESET_PHRASES))
            state = Conversation(filters=SearchFilters(size=previous.filters.size) if keep_size else SearchFilters())
        context = RequestContext(request_id=uuid4().hex)
        if plan.intent == "continue":
            targeted = plan.target.query or plan.target.position
            intent = (state.pending_intent or state.pending_action or state.intent
                      or ("search" if plan.size else "detail"))
            if targeted and intent not in PRODUCT_INTENTS:
                intent = "detail"
            if plan.size and (state.active or targeted) and intent not in ACTIONS:
                intent = "sizes"
            elif plan.size and not state.active and not targeted and intent not in PRODUCT_INTENTS:
                intent = "search"
            plan = plan.model_copy(update={"intent": intent})

        if plan.intent in PRODUCT_INTENTS:
            return await self._product_reply(plan, state, message, context)
        if plan.intent == "more":
            return await self._more_reply(state, context)
        if plan.intent in {"search", "promotions"}:
            updates = plan.filters.model_dump(exclude_unset=True)
            if plan.size and "size" not in updates:
                updates["size"] = plan.size
            # A new price condition replaces the previous one instead of stacking with it.
            for kind, other in (("max_price", "target_price"), ("target_price", "max_price")):
                if updates.get(kind) is not None and other not in updates:
                    updates[other] = None
            filters = SearchFilters.model_validate({**state.filters.model_dump(), **updates})
            if plan.intent == "promotions":
                filters = filters.model_copy(update={"on_sale": True})
            result = await self.tools.get("search_products")(filters.model_dump(), context)
            # When nothing fits the budget, the nearest product is offered on its own so "đôi đó" can refer to it.
            shown = tuple(map(ProductRef.from_product, result.products or ([result.nearest] if result.nearest else [])))
            return browse_reply(result, filters, promotions=plan.intent == "promotions"), Conversation(
                intent=plan.intent, filters=filters, shown=shown, seen=tuple(ref.id for ref in shown),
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
            return respond(reply), self._side_question(state, "categories")
        return general_reply(plan, state), self._side_question(state, plan.intent)

    @staticmethod
    def _side_question(state: Conversation, intent) -> Conversation:
        """Questions outside the shopping flow keep sport, size, budget and the product in focus."""
        return state if state.intent in SHOPPING_INTENTS else replace(state, intent=intent)

    async def _more_reply(self, state: Conversation, context: RequestContext) -> tuple[ChatReply, Conversation]:
        exclude = {*state.seen, *(ref.id for ref in state.shown), *([state.active.id] if state.active else [])}
        args = {**state.filters.model_dump(), "exclude_ids": tuple(sorted(exclude))}
        result = await self.tools.get("search_products")(args, context)
        reply = browse_reply(result, state.filters, promotions=bool(state.filters.on_sale), more=True)
        updated = replace(state, intent="more", pending_action=None, pending_intent=None,
                          seen=tuple(sorted(exclude | {p.id for p in result.products})))
        if result.products:
            updated = replace(updated, active=None, shown=tuple(map(ProductRef.from_product, result.products)))
        return reply, updated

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
        filters = state.filters.model_copy(update={"size": plan.size}) if plan.size else state.filters
        state = replace(state, intent=plan.intent, detail_size=size, pending_action=action, pending_intent=plan.intent,
                        filters=filters)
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
