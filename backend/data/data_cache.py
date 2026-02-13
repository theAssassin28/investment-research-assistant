"""In-memory TTL cache for financial data."""

import time
from typing import Any, Optional


class DataCache:
    """Simple in-memory cache with per-key TTL."""

    DEFAULT_TTL = 300  # 5 minutes

    def __init__(self):
        self._store: dict[str, tuple[Any, float]] = {}  # key -> (value, expires_at)

    def get(self, key: str) -> Optional[Any]:
        """Get a cached value, returning None if expired or missing."""
        if key not in self._store:
            return None
        value, expires_at = self._store[key]
        if time.time() > expires_at:
            del self._store[key]
            return None
        return value

    def set(self, key: str, value: Any, ttl: int | None = None) -> None:
        """Cache a value with a TTL in seconds."""
        ttl = ttl if ttl is not None else self.DEFAULT_TTL
        self._store[key] = (value, time.time() + ttl)

    def invalidate(self, key: str) -> None:
        """Remove a cached value."""
        self._store.pop(key, None)

    def clear(self) -> None:
        """Clear all cached values."""
        self._store.clear()
