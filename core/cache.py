"""Lightweight in-memory TTL cache for repeated Text-to-SQL queries (0 tokens on hit)."""

from __future__ import annotations

import hashlib
import time
from collections import OrderedDict
from typing import Any


class TTLQueryCache:
    """Bounded FIFO/LRU-style in-memory TTL cache safe for single-worker FastAPI."""

    def __init__(self, ttl_seconds: int = 300, max_size: int = 128) -> None:
        self.ttl_seconds = max(1, int(ttl_seconds))
        self.max_size = max(1, int(max_size))
        self._store: OrderedDict[str, tuple[float, Any]] = OrderedDict()

    @staticmethod
    def make_key(question: str, scope: str = "default") -> str:
        normalized = " ".join(question.lower().strip().split())
        digest = hashlib.sha256(f"{scope}::{normalized}".encode("utf-8")).hexdigest()[:24]
        return digest

    def get(self, key: str) -> Any | None:
        entry = self._store.get(key)
        if entry is None:
            return None
        expires_at, value = entry
        if time.monotonic() > expires_at:
            self._store.pop(key, None)
            return None
        self._store.move_to_end(key)
        return value

    def set(self, key: str, value: Any) -> None:
        if key in self._store:
            self._store.move_to_end(key)
        self._store[key] = (time.monotonic() + self.ttl_seconds, value)
        while len(self._store) > self.max_size:
            self._store.popitem(last=False)

    def clear(self) -> None:
        self._store.clear()
