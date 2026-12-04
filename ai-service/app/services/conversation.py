from dataclasses import dataclass, field
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.clients.xoai_api import Product
from app.services.catalog_search import SearchFilters, SearchText, Size

Intent = Literal[
    "chat", "advice", "categories", "search", "detail", "sizes", "price", "compare",
    "promotions", "policy", "buy", "add_cart", "payment", "cancel", "exchange",
    "order_status", "voucher", "support", "unsupported", "continue", "more",
]
Scope = Literal["new", "refine", "correct"]
PRODUCT_INTENTS = {"detail", "sizes", "price", "buy", "add_cart"}
ACTIONS = {"buy", "add_cart"}
SHOPPING_INTENTS = PRODUCT_INTENTS | {"compare", "search", "promotions", "more"}


class Target(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    query: SearchText | None = None
    position: Annotated[int, Field(ge=1, le=4)] | None = None


class Turn(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    intent: Intent
    scope: Scope = "refine"
    filters: SearchFilters = Field(default_factory=SearchFilters)
    target: Target = Field(default_factory=Target)
    size: Size | None = None
    comparison: Literal["cheapest", "fit", "overview"] = "overview"
    topic: Literal["payment", "shipping", "exchange", "cancellation", "other"] = "other"
    reply: Annotated[str, Field(max_length=500)] = ""


@dataclass(frozen=True)
class ProductRef:
    id: int
    name: str

    @classmethod
    def from_product(cls, product: Product) -> "ProductRef":
        return cls(product.id, " ".join(product.name.split())[:140])

    def summary(self) -> dict[str, int | str]:
        return {"id": self.id, "name": self.name}


@dataclass(frozen=True)
class Conversation:
    intent: Intent | None = None
    filters: SearchFilters = field(default_factory=SearchFilters)
    active: ProductRef | None = None
    shown: tuple[ProductRef, ...] = ()
    detail_size: str | None = None
    pending_action: Literal["buy", "add_cart"] | None = None
    pending_intent: Intent | None = None
    # Product ids already suggested for the current filters, so "more" never repeats them.
    seen: tuple[int, ...] = ()

    def summary(self) -> dict:
        return {
            "intent": self.intent, "filters": self.filters.model_dump(exclude_none=True),
            "active": self.active.summary() if self.active else None,
            "shown": [p.summary() for p in self.shown], "detail_size": self.detail_size,
            "pending_action": self.pending_action, "pending_intent": self.pending_intent,
        }
