from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.clients.xoai_api import Id, Money

SessionId = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_-]{43}$")]


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)]
    session_id: SessionId | None = None


class ProductCard(BaseModel):
    id: Id
    name: str
    price: Money | None


class ShopLink(BaseModel):
    label: str
    path: Literal["/", "/cart", "/checkout", "/orders", "/login"]


class ChatReply(BaseModel):
    reply: str
    products: list[ProductCard] = Field(default_factory=list)
    links: list[ShopLink] = Field(default_factory=list)


class ChatResponse(ChatReply):
    session_id: SessionId
