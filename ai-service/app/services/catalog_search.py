import re
import unicodedata
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.clients.xoai_api import Product, XoaiCatalog

SearchText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=100)]
Size = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=20)]

SPORTS = {
    "da banh": "bong da", "da bong": "bong da", "football": "bong da", "soccer": "bong da",
    "volleyball": "bong chuyen", "badminton": "cau long", "basketball": "bong ro",
    "chay bo": "chay bo", "running": "chay bo",
}
KNOWN_BRANDS = ("nike", "adidas", "puma", "asics", "mizuno", "yonex", "victor", "lining", "li ning",
                "new balance", "anta", "under armour", "reebok", "skechers", "fila")


def normalized(text: str) -> str:
    simplified = unicodedata.normalize("NFKD", text.casefold().replace("đ", "d"))
    return " ".join(re.findall(r"[^\W_]+", "".join(c for c in simplified if not unicodedata.combining(c))))


def sport(text: str) -> str:
    name = normalized(text).removeprefix("giay ")
    return SPORTS.get(name, name)


def size_key(text: str) -> str:
    return text.casefold().strip().removeprefix("eu ").replace(",", ".").removesuffix(".0")


def product_name_matches(name: str, query: str) -> bool:
    return set(normalized(query).split()) <= set(normalized(name).split())


def has_brand(product: Product, brand: str) -> bool:
    name = normalized(product.name).removeprefix("giay ")
    expected = normalized(brand)
    return bool(expected) and (name == expected or name.startswith(f"{expected} "))


class SearchFilters(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    brand: SearchText | None = None
    category: SearchText | None = None
    size: Size | None = None
    max_price: Annotated[int, Field(gt=0, le=1_000_000_000)] | None = None
    # A price the shopper aims for ("giá 1tr5"): products within ±TARGET_BAND, closest first.
    target_price: Annotated[int, Field(gt=0, le=1_000_000_000)] | None = None
    on_sale: bool | None = None


TARGET_BAND = 0.2


def price_band(target: int) -> tuple[int, int]:
    return round(target * (1 - TARGET_BAND)), round(target * (1 + TARGET_BAND))


Reason = Literal["category", "no_match", "brand_metadata", "size", "stock", "budget", "metadata", "sale",
                 "exhausted", "price_range"]


@dataclass(frozen=True)
class SearchResult:
    products: tuple[Product, ...]
    reason: Reason | None = None
    complete: bool = True
    # When the budget excludes everything, the in-stock match closest to it (never shown as a result).
    nearest: Product | None = None


def stock_for(product: Product, size: str | None = None) -> int | None:
    if product.variants is None:
        return None
    variants = [v for v in product.variants if size is None or size_key(v.size) == size_key(size)]
    if any(v.stock for v in variants):
        return sum(v.stock or 0 for v in variants)
    return None if any(v.stock is None for v in variants) else 0


def match_filters(products: Iterable[Product], filters: SearchFilters, *, complete: bool = True,
                  require_stock: bool = True, exclude: frozenset[int] = frozenset()) -> SearchResult:
    candidates = list(products)

    def empty(reason: Reason) -> SearchResult:
        return SearchResult((), reason, complete)

    if not candidates:
        return empty("no_match")
    if filters.brand:
        matching = [p for p in candidates if has_brand(p, filters.brand)]
        if not matching:
            unknown = any(not any(has_brand(p, brand) for brand in KNOWN_BRANDS) for p in candidates)
            return empty("brand_metadata" if unknown else "no_match")
        candidates = matching
    if filters.size:
        matching = [p for p in candidates if any(size_key(v.size) == size_key(filters.size) for v in p.variants or ())]
        if not matching:
            return empty("metadata" if any(p.variants is None for p in candidates) else "size")
        candidates = matching
    if require_stock:
        matching = [p for p in candidates if (stock_for(p, filters.size) or 0) > 0]
        if not matching:
            return empty("metadata" if any(stock_for(p, filters.size) is None for p in candidates) else "stock")
        candidates = matching
    if filters.max_price is not None:
        matching = [p for p in candidates if p.price is not None and p.price <= filters.max_price]
        if not matching:
            if any(p.price is None for p in candidates):
                return empty("metadata")
            cheapest = min(candidates, key=lambda p: (p.price, p.id))
            return SearchResult((), "budget", complete, nearest=cheapest)
        candidates = matching
    if filters.target_price is not None:
        target = filters.target_price
        low, high = price_band(target)
        priced = [p for p in candidates if p.price is not None]
        matching = [p for p in priced if low <= p.price <= high]
        if not matching:
            if not priced:
                return empty("metadata")
            closest = min(priced, key=lambda p: (abs(p.price - target), p.price, p.id))
            return SearchResult((), "price_range", complete, nearest=closest)
        candidates = matching
    if filters.on_sale:
        matching = [p for p in candidates if p.on_sale]
        if not matching:
            unknown = any(p.base_price is None or p.sale_price is None for p in candidates)
            return empty("metadata" if unknown else "sale")
        candidates = matching
    if exclude:
        candidates = [p for p in candidates if p.id not in exclude]
        if not candidates:
            return empty("exhausted")
    if filters.target_price is not None:
        candidates.sort(key=lambda p: (abs(p.price - filters.target_price), p.price, p.id))
    else:
        candidates.sort(key=lambda p: (p.price is None, p.price or 0, p.id))
    return SearchResult(tuple(candidates[:4]), complete=complete)


async def search(catalog: XoaiCatalog, filters: SearchFilters,
                 exclude: frozenset[int] = frozenset()) -> SearchResult:
    category_id = None
    if filters.category:
        matching = [c.id for c in await catalog.categories() if sport(c.name) == sport(filters.category)]
        if len(matching) != 1:
            return SearchResult((), "category")
        category_id = matching[0]
    products, complete = await catalog.products(category_id)
    if category_id is not None:
        products = [p for p in products if p.category_id == category_id]
    return match_filters(products, filters, complete=complete, exclude=exclude)


async def named_products(catalog: XoaiCatalog, query: str) -> tuple[list[Product], bool]:
    if len(normalized(query)) < 2:
        return [], True
    rows, complete = await catalog.products(query=query)
    matching = [p for p in rows if product_name_matches(p.name, query)]
    exact = [p for p in matching if normalized(p.name) == normalized(query)]
    return (exact or matching)[:4], complete
