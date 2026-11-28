import pytest
from aicore.llm.base import Usage
from aicore.observability.usage import UsageTracker


def test_cost_and_calls():
    tracker = UsageTracker()
    tracker.add(Usage(1_000_000, 0))
    tracker.add(Usage(0, 500_000))
    assert tracker.llm_calls == 2
    assert tracker.cost_usd(1.0, 4.0) == pytest.approx(3.0)
    assert tracker.latency_ms() >= 0
