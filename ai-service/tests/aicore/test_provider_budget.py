import httpx
import pytest
from aicore.errors import ProviderRateLimit
from aicore.llm.provider_budget import ProviderBudget


def test_inflight_tokens_hold_budget_until_usage_is_known(monkeypatch):
    now = 0
    monkeypatch.setattr("aicore.llm.provider_budget.monotonic", lambda: now)
    budget = ProviderBudget(tokens_per_minute=1000)
    reservation = budget.reserve(800)
    with pytest.raises(ProviderRateLimit, match="rate limit"):
        budget.reserve(300)
    reservation.tokens = 600
    budget.reserve(300)
    now = 60
    assert budget.reserve(900).tokens == 900


def test_exhausted_groq_headers_block_next_provider_request(monkeypatch):
    now = 0
    monkeypatch.setattr("aicore.llm.provider_budget.monotonic", lambda: now)
    budget = ProviderBudget()
    budget.observe(httpx.Headers({"x-ratelimit-remaining-tokens": "0", "x-ratelimit-reset-tokens": "1m2.5s"}),
                   throttled=False)
    with pytest.raises(ProviderRateLimit) as exc:
        budget.reserve(1000)
    assert exc.value.retry_after == 62.5
    now = 63
    assert budget.reserve(1000).tokens == 1000
