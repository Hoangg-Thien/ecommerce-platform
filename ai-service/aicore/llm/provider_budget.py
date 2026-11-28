import math
import re
from collections import deque
from dataclasses import dataclass
from time import monotonic

import httpx

from aicore.errors import ProviderError, ProviderRateLimit


@dataclass
class Reservation:
    time: float
    tokens: int


def delay_from_header(value: str | None) -> float | None:
    if not value:
        return None
    if re.fullmatch(r"\d+(?:\.\d+)?", value):
        seconds = float(value)
    else:
        duration = re.fullmatch(r"(?:(\d+)h)?(?:(\d+)m)?(?:(\d+(?:\.\d+)?)s)?", value)
        if duration is None:
            return None
        hours, minutes, seconds = (float(part or 0) for part in duration.groups())
        seconds += 3600 * hours + 60 * minutes
    return max(1, min(seconds, 86400)) if math.isfinite(seconds) else None


class ProviderBudget:
    """Single-event-loop reservations prevent concurrent turns from overshooting the local budget."""

    def __init__(self, requests_per_minute: int = 25, requests_per_day: int = 900,
                 tokens_per_minute: int = 7800, tokens_per_day: int = 190_000):
        self.requests_per_minute = requests_per_minute
        self.requests_per_day = requests_per_day
        self.tokens_per_minute = tokens_per_minute
        self.tokens_per_day = tokens_per_day
        self._minute: deque[Reservation] = deque()
        self._day: deque[Reservation] = deque()
        self._resume_at = 0.0

    def reserve(self, tokens: int) -> Reservation:
        if tokens > min(self.tokens_per_minute, self.tokens_per_day):
            raise ProviderError("Chat completion exceeds the local token budget")
        now = monotonic()
        for limit, seconds, requests, token_limit in (
            (self._minute, 60, self.requests_per_minute, self.tokens_per_minute),
            (self._day, 86400, self.requests_per_day, self.tokens_per_day),
        ):
            while limit and limit[0].time + seconds <= now:
                limit.popleft()
            if limit and (len(limit) >= requests or sum(call.tokens for call in limit) + tokens > token_limit):
                raise ProviderRateLimit(max(1, limit[0].time + seconds - now))
        if now < self._resume_at:
            raise ProviderRateLimit(self._resume_at - now)
        call = Reservation(now, tokens)
        self._minute.append(call)
        self._day.append(call)
        return call

    def observe(self, headers: httpx.Headers, *, throttled: bool) -> float:
        delays = [delay_from_header(headers.get("retry-after"))] if throttled else []
        for kind in ("requests", "tokens"):
            if headers.get(f"x-ratelimit-remaining-{kind}") == "0":
                delays.append(delay_from_header(headers.get(f"x-ratelimit-reset-{kind}")))
        delay = max((value for value in delays if value is not None), default=30 if throttled else 0)
        if delay:
            self._resume_at = max(self._resume_at, monotonic() + delay)
        return delay
