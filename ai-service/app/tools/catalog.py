from aicore.context import RequestContext
from aicore.tools.base import Tool
from aicore.tools.registry import ToolRegistry
from pydantic import BaseModel, ConfigDict

from app.clients.xoai_api import Category, Id, Product, XoaiCatalog
from app.services.catalog_search import (
    SearchFilters,
    SearchResult,
    SearchText,
    named_products,
    search,
)


class EmptyArgs(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class ProductArgs(EmptyArgs):
    product_id: Id


class NameArgs(EmptyArgs):
    query: SearchText


class SearchArgs(SearchFilters):
    exclude_ids: tuple[Id, ...] = ()


class CatalogTool[InT: BaseModel, OutT](Tool[InT, OutT]):
    def __init__(self, catalog: XoaiCatalog):
        self.catalog = catalog


class SearchProducts(CatalogTool[SearchArgs, SearchResult]):
    name = "search_products"
    description = "Tìm sản phẩm đang bán theo điều kiện đã xác nhận, bỏ qua các mã đã gợi ý."
    Input = SearchArgs

    async def run(self, args: SearchArgs, context: RequestContext) -> SearchResult:
        filters = SearchFilters.model_validate(args.model_dump(exclude={"exclude_ids"}))
        return await search(self.catalog, filters, frozenset(args.exclude_ids))


class FindProductsByName(CatalogTool[NameArgs, tuple[list[Product], bool]]):
    name = "find_products_by_name"
    description = "Xác định mã sản phẩm theo tên hiển thị."
    Input = NameArgs

    async def run(self, args: NameArgs, context: RequestContext) -> tuple[list[Product], bool]:
        return await named_products(self.catalog, args.query)


class GetProductDetail(CatalogTool[ProductArgs, Product | None]):
    name = "get_product_detail"
    description = "Kiểm tra giá hiện tại và biến thể của một mã catalog đã xác nhận."
    Input = ProductArgs

    async def run(self, args: ProductArgs, context: RequestContext) -> Product | None:
        return await self.catalog.detail(args.product_id)


class ListCategories(CatalogTool[EmptyArgs, list[Category]]):
    name = "list_categories"
    description = "Đọc danh mục XOÀI công khai."
    Input = EmptyArgs

    async def run(self, args: EmptyArgs, context: RequestContext) -> list[Category]:
        return await self.catalog.categories()


def catalog_tools(catalog: XoaiCatalog) -> ToolRegistry:
    return ToolRegistry([SearchProducts(catalog), FindProductsByName(catalog),
                         GetProductDetail(catalog), ListCategories(catalog)])
