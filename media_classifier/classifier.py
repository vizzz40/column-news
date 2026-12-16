"""Classify an article using its URL and the publisher name from the fetcher."""

import sqlite3
from collections import OrderedDict
from collections.abc import Callable
from math import isfinite
from time import monotonic

from .catalogue import alias_key, find_type
from .domain import normalize_domain


def classify_source(url: str | None, source_name: str | None, database: sqlite3.Connection) -> str:
    """Use Lara's lookup order: publisher domain, source alias, then Unknown."""
    return _lookup_type(database, normalize_domain(url), alias_key(source_name))


def _lookup_type(database: sqlite3.Connection, domain: str | None, alias: str) -> str:
    return (
        find_type(database, 'domain', domain)
        or find_type(database, 'alias', alias)
        or 'Unknown'
    )


class CachedClassifier:
    """Reuse recent results from one open catalogue, including Unknown results."""

    def __init__(
        self,
        database: sqlite3.Connection,
        *,
        ttl_seconds: float = 300.0,
        max_entries: int = 256,
        clock: Callable[[], float] = monotonic,
    ) -> None:
        if not isfinite(ttl_seconds) or ttl_seconds <= 0 or max_entries < 1:
            raise ValueError('Cache lifetime and capacity must be positive and finite')

        self._database = database
        self._ttl_seconds = ttl_seconds
        self._max_entries = max_entries
        self._clock = clock
        self._entries: OrderedDict[tuple[str | None, str], tuple[float, str]] = OrderedDict()

    def classify(self, url: str | None, source_name: str | None) -> str:
        # A wrapper URL can represent any publisher, so include the source alias in the key.
        key = (normalize_domain(url), alias_key(source_name))
        entry = self._entries.get(key)
        if entry is not None and self._clock() < entry[0]:
            self._entries.move_to_end(key)
            return entry[1]

        source_type = _lookup_type(self._database, *key)
        self._entries[key] = (self._clock() + self._ttl_seconds, source_type)
        self._entries.move_to_end(key)
        if len(self._entries) > self._max_entries:
            self._entries.popitem(last=False)
        return source_type
