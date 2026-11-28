import secrets
from collections import OrderedDict, deque
from contextlib import contextmanager
from time import monotonic

from app.services.conversation import Conversation


class SessionExpired(Exception):
    pass


class SessionBusy(Exception):
    pass


class ChatBusy(Exception):
    pass


class SessionStore:
    def __init__(self, ttl_s: int, capacity: int, concurrency: int):
        self.ttl_s = ttl_s
        self.capacity = capacity
        self.concurrency = concurrency
        self.entries: OrderedDict[str, tuple[float, Conversation]] = OrderedDict()
        self.inflight: set[str] = set()

    @contextmanager
    def open(self, supplied: str | None):
        now = monotonic()
        # Saved sessions are ordered by expiry; reads do not change that order.
        while self.entries and next(iter(self.entries.values()))[0] <= now:
            self.entries.popitem(last=False)
        if supplied in self.inflight:
            raise SessionBusy
        if supplied is not None and supplied not in self.entries:
            raise SessionExpired
        if len(self.inflight) >= min(self.concurrency, self.capacity):
            raise ChatBusy
        session_id = supplied or secrets.token_urlsafe(32)
        state = self.entries[session_id][1] if supplied else Conversation()
        self.inflight.add(session_id)
        try:
            yield session_id, state
        finally:
            self.inflight.remove(session_id)

    def save(self, session_id: str, state: Conversation) -> None:
        self.entries[session_id] = (monotonic() + self.ttl_s, state)
        self.entries.move_to_end(session_id)
        if len(self.entries) > self.capacity:
            oldest = next(key for key in self.entries if key not in self.inflight)
            self.entries.pop(oldest)


class ClientRateLimit:
    def __init__(self, rpm: int):
        self.rpm = rpm
        self.buckets: OrderedDict[str, deque[float]] = OrderedDict()

    def consume(self, client: str) -> bool:
        now = monotonic()
        cutoff = now - 60
        while self.buckets and next(iter(self.buckets.values()))[-1] <= cutoff:
            self.buckets.popitem(last=False)
        if client not in self.buckets:
            if len(self.buckets) >= 4096:
                return False
            self.buckets[client] = deque()
        bucket = self.buckets[client]
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()
        if len(bucket) >= self.rpm:
            return False
        bucket.append(now)
        self.buckets.move_to_end(client)
        return True
