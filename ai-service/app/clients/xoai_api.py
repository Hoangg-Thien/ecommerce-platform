from typing import Annotated

import httpx
from aicore.errors import ToolError
from pydantic import BaseModel, Field, TypeAdapter, ValidationError

Id = Annotated[int, Field(strict=True, ge=1, le=9007199254740991)]
Money = Annotated[float, Field(strict=True, ge=0, allow_inf_nan=False)]


class CatalogError(ToolError):
    pass


class CatalogTimeout(CatalogError):
    pass


class Category(BaseModel):
    id: Id
    name: Annotated[str, Field(min_length=1, max_length=255)]


class Variant(BaseModel):
    size: Annotated[str, Field(min_length=1, max_length=30)]
    stock: Annotated[int, Field(strict=True, ge=0)] | None = None


class Product(BaseModel):
    id: Id
    name: Annotated[str, Field(min_length=1, max_length=255)]
    base_price: Money | None = Field(None, validation_alias="price")
    sale_price: Money | None = Field(None, validation_alias="salePrice")
    category_id: Id | None = Field(None, validation_alias="categoryId")
    category_name: str | None = Field(None, validation_alias="categoryName")
    variants: list[Variant] | None = None

    @property
    def price(self) -> float | None:
        return self.sale_price if self.sale_price is not None else self.base_price

    @property
    def on_sale(self) -> bool:
        return self.sale_price is not None and self.base_price is not None and self.sale_price < self.base_price


class Page(BaseModel):
    content: Annotated[list[Product], Field(max_length=50)]
    pageNo: Annotated[int, Field(strict=True, ge=0)]
    totalPages: Annotated[int, Field(strict=True, ge=0)]
    last: bool


CATEGORIES = TypeAdapter(list[Category])
PRODUCT = TypeAdapter(Product)
PAGE = TypeAdapter(Page)


class XoaiCatalog:
    """Fixed, public Spring Boot catalog paths. Each operation is a bounded GET."""

    MAX_PAGES = 10

    def __init__(self, http: httpx.AsyncClient):
        self.http = http

    async def _get[T](self, path: str, schema: TypeAdapter[T], *,
                      params: dict | None = None, missing_ok: bool = False) -> T | None:
        try:
            response = await self.http.get(f"/api/v1/{path}", params=params)
            if response.status_code == 404 and missing_ok:
                return None
            response.raise_for_status()
            return schema.validate_json(response.content)
        except httpx.TimeoutException:
            raise CatalogTimeout("Catalog timeout") from None
        except (httpx.HTTPError, ValidationError):
            raise CatalogError("Catalog unavailable or invalid response") from None

    async def categories(self) -> list[Category]:
        return await self._get("categories", CATEGORIES)

    async def detail(self, product_id: int) -> Product | None:
        product = await self._get(f"products/{product_id}", PRODUCT, missing_ok=True)
        if product is not None and product.id != product_id:
            raise CatalogError("Catalog returned a different product ID")
        return product

    async def products(self, category_id: int | None = None, query: str | None = None
                       ) -> tuple[list[Product], bool]:
        products: dict[int, Product] = {}
        params = {"size": 50}
        if category_id is not None:
            params["categoryId"] = category_id
        if query:
            params["q"] = query
        for number in range(self.MAX_PAGES):
            page = await self._get("products", PAGE, params={**params, "page": number})
            if page.pageNo != number or page.last != (number + 1 >= page.totalPages):
                raise CatalogError("Catalog pagination inconsistent")
            for product in page.content:
                products[product.id] = product
            if page.last:
                return list(products.values()), True
        return list(products.values()), False
