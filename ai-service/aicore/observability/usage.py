import time
from dataclasses import dataclass, field

from ..llm.base import Usage


@dataclass
class UsageTracker:
    """Track provider usage and elapsed time for the current turn."""

    input_tokens: int = 0
    output_tokens: int = 0
    llm_calls: int = 0
    started: float = field(default_factory=time.perf_counter)

    def add(self, usage: Usage) -> None:
        self.input_tokens += usage.input_tokens
        self.output_tokens += usage.output_tokens
        self.llm_calls += 1

    def latency_ms(self) -> float:
        return (time.perf_counter() - self.started) * 1000

    def cost_usd(self, input_per_mtok: float, output_per_mtok: float) -> float:
        """Giá theo USD / 1 triệu token; app truyền vào theo bảng giá của provider đã chọn."""
        return (self.input_tokens * input_per_mtok + self.output_tokens * output_per_mtok) / 1_000_000
