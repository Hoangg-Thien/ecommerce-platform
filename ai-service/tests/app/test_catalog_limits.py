import httpx
import pytest
from app.clients.xoai_api import Product, XoaiCatalog
from app.services.catalog_search import SearchFilters, match_filters, search
from app.services.sessions import ChatBusy, SessionBusy, SessionExpired, SessionStore

from tests.app.test_xoai_behavior import ROWS, product


@pytest.mark.parametrize(("rows", "filters", "reason"), [
    ([ROWS[6]], {"brand": "Nike"}, "brand_metadata"),
    ([ROWS[1]], {"size": "50"}, "size"),
    ([ROWS[1]], {"size": "41"}, "stock"),
    ([ROWS[0]], {"max_price": 800000}, "budget"),
    ([product(88, "Nike Incomplete", 1, None)], {"max_price": 1200000}, "metadata"),
    ([product(89, "Nike Incomplete", 1, 100000, variants=(("41", None),))], {"size": "41"}, "metadata"),
    ([{**ROWS[1], "salePrice": ROWS[1]["price"]}], {"on_sale": True}, "sale"),
])
def test_search_reports_specific_absence(rows, filters, reason):
    result = match_filters([Product.model_validate(row) for row in rows], SearchFilters(**filters))
    assert result.reason == reason and result.products == ()


async def test_search_reads_second_page_and_validates_category_again():
    def handle(request):
        if request.url.path.endswith("categories"):
            return httpx.Response(200, json=[{"id": 1, "name": "Bóng đá"}])
        assert request.url.params["categoryId"] == "1"
        page = int(request.url.params["page"])
        content = [ROWS[3]] if page == 0 else [ROWS[0]]
        return httpx.Response(200, json={"content": content, "pageNo": page, "totalPages": 2, "last": page == 1})

    async with httpx.AsyncClient(base_url="http://catalog.test", transport=httpx.MockTransport(handle)) as http:
        result = await search(XoaiCatalog(http), SearchFilters(category="đá bóng", brand="Nike", size="41", max_price=900000))
    assert result.complete and [p.id for p in result.products] == [1]


def test_session_admission_capacity_and_ttl(monkeypatch):
    age = 0
    monkeypatch.setattr("app.services.sessions.monotonic", lambda: age)
    sessions = SessionStore(ttl_s=10, capacity=1, concurrency=1)
    with sessions.open(None) as (first, state):
        sessions.save(first, state)
        with pytest.raises(SessionBusy), sessions.open(first):
            pass
        with pytest.raises(ChatBusy), sessions.open(None):
            pass
    with sessions.open(None) as (second, state):
        sessions.save(second, state)
    with pytest.raises(SessionExpired), sessions.open(first):
        pass
    age = 11
    with pytest.raises(SessionExpired), sessions.open(second):
        pass
