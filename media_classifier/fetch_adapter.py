"""Adapter that adds a publisher category while keeping article fields."""
from __future__ import annotations

import sqlite3
from dataclasses import asdict, is_dataclass
from typing import Any, Mapping

from .classifier import classify_source


def classify_article(article: Any, connection: sqlite3.Connection) -> dict[str, Any]:
    """Return original article fields plus ``source_type``.

    Accepts mappings and dataclass-style article objects. Publisher name may be
    stored as either ``source_name`` or ``source``.
    """
    if isinstance(article, Mapping):
        fields = dict(article)
    elif is_dataclass(article):
        fields = asdict(article)
    elif hasattr(article, "__dict__"):
        fields = dict(vars(article))
    else:
        raise TypeError("article must be a mapping or an object with fields")
    fields["source_type"] = classify_source(
        connection, fields.get("url"), fields.get("source_name") or fields.get("source")
    )
    return fields
