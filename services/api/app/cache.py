"""
HealthCore — In-memory TTL cache.

Provides a simple, thread-safe-ish (for uvicorn single-process) cache with
time-based expiry.  Cache entries are stored as (value, expiry_timestamp)
tuples and evicted on read if expired.

This is intentionally *not* a distributed cache — it lives in the process
memory.  In a multi-worker uvicorn deployment each worker would have its
own cache.  The current HealthCore deployment uses a single worker, so
this limitation is acceptable for the optimisation sprint.
"""

from __future__ import annotations

import time
from threading import Lock
from typing import Any, Callable, Generic, TypeVar

T = TypeVar("T")


class TTLCache(Generic[T]):
    """In-memory cache with per-key TTL.

    Thread-safe via a reentrant lock.
    """

    def __init__(self, default_ttl_seconds: int = 60) -> None:
        self._default_ttl = default_ttl_seconds
        self._store: dict[str, tuple[T, float]] = {}
        self._lock = Lock()

    # ── Public API ────────────────────────────────────────────────────────────

    def get(self, key: str) -> T | None:
        """Return the cached value for *key*, or None if missing/expired.

        Expired entries are evicted on access (lazy eviction).
        """
        with self._lock:
            entry = self._store.get(key)
            if entry is None:
                return None
            value, expiry = entry
            if time.monotonic() > expiry:
                del self._store[key]
                return None
            return value

    def set(self, key: str, value: T, ttl_seconds: int | None = None) -> None:
        """Store *value* under *key* with the given TTL (or the default)."""
        ttl = ttl_seconds if ttl_seconds is not None else self._default_ttl
        with self._lock:
            self._store[key] = (value, time.monotonic() + ttl)

    def delete(self, key: str) -> None:
        """Remove *key* from the cache if it exists."""
        with self._lock:
            self._store.pop(key, None)

    def clear(self) -> None:
        """Remove all entries from the cache."""
        with self._lock:
            self._store.clear()

    def delete_by_pattern(self, pattern: str) -> int:
        """Delete all keys containing *pattern* (substring match).

        Returns the number of deleted entries.
        Useful for invalidation: e.g. ``delete_by_pattern("/api/incidents")``.
        """
        deleted = 0
        with self._lock:
            for key in list(self._store.keys()):
                if pattern in key:
                    del self._store[key]
                    deleted += 1
        return deleted


# ── Convenience function for decorator-style caching ──────────────────────


def cached(
    cache: TTLCache[T],
    key_builder: Callable[..., str] | None = None,
    ttl_seconds: int | None = None,
) -> Callable[[Callable[..., T]], Callable[..., T]]:
    """Decorator that caches the return value of an async or sync function.

    Usage::

        cache = TTLCache[str]()

        @cached(cache, ttl_seconds=30)
        async def get_data(param: str) -> dict:
            ...

    By default the cache key is ``f"{func.__name__}({args},{kwargs})"``.
    Provide a custom *key_builder* to control the cache key.
    """
    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        import asyncio
        import functools

        @functools.wraps(func)
        async def async_wrapper(*args: Any, **kwargs: Any) -> T:
            key = key_builder(*args, **kwargs) if key_builder else _default_key(func, args, kwargs)
            result = cache.get(key)
            if result is not None:
                return result
            result = await func(*args, **kwargs)
            cache.set(key, result, ttl_seconds)
            return result

        @functools.wraps(func)
        def sync_wrapper(*args: Any, **kwargs: Any) -> T:
            key = key_builder(*args, **kwargs) if key_builder else _default_key(func, args, kwargs)
            result = cache.get(key)
            if result is not None:
                return result
            result = func(*args, **kwargs)
            cache.set(key, result, ttl_seconds)
            return result

        if asyncio.iscoroutinefunction(func):
            return async_wrapper  # type: ignore
        return sync_wrapper  # type: ignore

    return decorator


def _default_key(func: Callable, args: tuple, kwargs: dict) -> str:
    """Build a cache key from the function name and its arguments."""
    parts = [func.__name__]
    parts.extend(str(a) for a in args)
    parts.extend(f"{k}={v}" for k, v in sorted(kwargs.items()))
    return ":".join(parts)