"""Publisher category lookup with an expiring SQLite result cache."""
from __future__ import annotations

import sqlite3
import time
from typing import Optional

from .catalogue import SUPPORTED_SOURCE_TYPES, alias_key, create_tables
from .domain import normalize_domain

UNKNOWN = "Unknown"
DEFAULT_CACHE_TTL_SECONDS = 3600


def classify_source(
    connection: sqlite3.Connection,
    url: Optional[str],
    source_name: Optional[str],
    *,
    cache_ttl_seconds: int = DEFAULT_CACHE_TTL_SECONDS,
    now: Optional[float] = None,
) -> str:
    """Look up a known domain, then a source-name alias, else return Unknown."""
    create_tables(connection)
    timestamp = time.time() if now is None else now
    domain = normalize_domain(url)
    name_key = alias_key(source_name) if isinstance(source_name, str) else ""
    cache_key = f"{domain or ''}|{name_key}"

    if cache_ttl_seconds > 0:
        cached = connection.execute(
            "SELECT source_type FROM classification_cache "
            "WHERE cache_key = ? AND expires_at > ?",
            (cache_key, timestamp),
        ).fetchone()
        if cached:
            return cached[0]
        connection.execute(
            "DELETE FROM classification_cache WHERE cache_key = ? AND expires_at <= ?",
            (cache_key, timestamp),
        )

    match = None
    if domain:
        match = connection.execute(
            "SELECT outlets.source_type FROM domains "
            "JOIN outlets ON outlets.name = domains.outlet_name WHERE domains.domain = ?",
            (domain.casefold(),),
        ).fetchone()
    if match is None and name_key:
        match = connection.execute(
            "SELECT outlets.source_type FROM aliases "
            "JOIN outlets ON outlets.name = aliases.outlet_name WHERE aliases.alias_key = ?",
            (name_key,),
        ).fetchone()

    category = match[0] if match and match[0] in SUPPORTED_SOURCE_TYPES else UNKNOWN
    if cache_ttl_seconds > 0:
        connection.execute(
            "INSERT OR REPLACE INTO classification_cache (cache_key, source_type, expires_at) "
            "VALUES (?, ?, ?)",
            (cache_key, category, timestamp + cache_ttl_seconds),
        )
    connection.commit()
    return category
