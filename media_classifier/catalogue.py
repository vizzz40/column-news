"""SQLite storage and CSV loading for the publisher catalogue."""
from __future__ import annotations

import csv
import sqlite3
from pathlib import Path
from typing import Optional

from .domain import normalize_domain

SUPPORTED_SOURCE_TYPES = {"Legacy Media", "Digital Native", "Creator & Community"}


def create_tables(connection: sqlite3.Connection) -> None:
    """Create the catalogue and expiring-result-cache tables."""
    connection.execute("PRAGMA foreign_keys = ON")
    connection.executescript("""
        CREATE TABLE IF NOT EXISTS outlets (
            name TEXT PRIMARY KEY,
            source_type TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS domains (
            domain TEXT PRIMARY KEY,
            outlet_name TEXT NOT NULL REFERENCES outlets(name) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS aliases (
            alias_key TEXT PRIMARY KEY,
            outlet_name TEXT NOT NULL REFERENCES outlets(name) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS classification_cache (
            cache_key TEXT PRIMARY KEY,
            source_type TEXT NOT NULL,
            expires_at REAL NOT NULL
        );
    """)


def alias_key(value: str) -> str:
    """Normalize a publisher name for case- and spacing-insensitive lookup."""
    return " ".join(value.split()).casefold()


def load_catalogue(connection: sqlite3.Connection, csv_path: str | Path) -> int:
    """Load catalogue CSV rows into SQLite; return the number of source rows.

    Website-like values in the aliases cell become domain keys. Other values
    become publisher-name aliases. Institutional/government rows are kept in
    SQLite, but currently classify as Unknown because the slide taxonomy lists
    only three categories; this remains a team decision for Sprint 3.
    """
    create_tables(connection)
    path = Path(csv_path)
    with path.open(newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        required = {"canonical_name", "source_type", "canonical_domain", "aliases"}
        if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
            raise ValueError("Catalogue CSV is missing required columns")
        rows = list(reader)

    with connection:
        connection.execute("DELETE FROM classification_cache")
        connection.execute("DELETE FROM domains")
        connection.execute("DELETE FROM aliases")
        connection.execute("DELETE FROM outlets")
        for row in rows:
            name = (row.get("canonical_name") or "").strip()
            source_type = (row.get("source_type") or "").strip()
            if not name or not source_type:
                continue
            connection.execute(
                "INSERT INTO outlets (name, source_type) VALUES (?, ?)",
                (name, source_type),
            )
            domain = normalize_domain(row.get("canonical_domain"))
            if domain:
                connection.execute(
                    "INSERT OR IGNORE INTO domains (domain, outlet_name) VALUES (?, ?)",
                    (domain.casefold(), name),
                )
            for value in (row.get("aliases") or "").split(";"):
                alias = value.strip()
                if not alias:
                    continue
                alias_domain = normalize_domain(alias)
                if alias_domain and ("." in alias or "://" in alias):
                    connection.execute(
                        "INSERT OR IGNORE INTO domains (domain, outlet_name) VALUES (?, ?)",
                        (alias_domain.casefold(), name),
                    )
                # Keep every supplied alias as a name too. Some feeds put a
                # publisher label such as "Bloomberg.com" in the source field
                # while the article URL itself points to Google News.
                connection.execute(
                    "INSERT OR IGNORE INTO aliases (alias_key, outlet_name) VALUES (?, ?)",
                    (alias_key(alias), name),
                )
            connection.execute(
                "INSERT OR IGNORE INTO aliases (alias_key, outlet_name) VALUES (?, ?)",
                (alias_key(name), name),
            )
    return len(rows)
