""" CN-2 (known source category) and CN-3 (Unknown).

This expects CN-1 function to be available as:
media_classifier.domain.normalize_domain(url)

The catalogue entries below are examples.
"""

from pathlib import Path
import sqlite3 

from media_classifier.domain import normalize_domain


DATABASE_FILE = Path("data/outlets.db")


def make_database(connection):
    """Create the three small tables and add example catalogue entries."""
    connection.execute("PRAGMA foreign_keys = ON")

    connection.executescript("""
        CREATE TABLE IF NOT EXISTS outlets (
            name TEXT PRIMARY KEY,
            source_type TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS domains (
            domain TEXT PRIMARY KEY,
            outlet_name TEXT NOT NULL REFERENCES outlets(name)
        );

        CREATE TABLE IF NOT EXISTS aliases (
            alias_key TEXT PRIMARY KEY,
            outlet_name TEXT NOT NULL REFERENCES outlets(name)
        );
    """)

    # Example catalogue rows. The team can add or change these later.
    example_outlets = [
        ("ANSA", "Legacy Media", ["ansa.it"], ["ANSA", "Agenzia ANSA"]),
        ("Il Post", "Digital Native", ["ilpost.it"], ["Il Post"]),
    ]

    for name, source_type, domains, aliases in example_outlets:
        connection.execute(
            "INSERT OR IGNORE INTO outlets (name, source_type) VALUES (?, ?)",
            (name, source_type),
        )

        for domain in domains:
            connection.execute(
                "INSERT OR IGNORE INTO domains (domain, outlet_name) VALUES (?, ?)",
                (domain.lower(), name),
            )

        # Save names in lowercase so matching ignores capitalization/spaces.
        for alias in [name, *aliases]:
            connection.execute(
                "INSERT OR IGNORE INTO aliases (alias_key, outlet_name) VALUES (?, ?)",
                (alias.strip().casefold(), name),
            )

    connection.commit()


def classify_source(connection, url, source_name):
    # Workflow: article → clean its URL → look up domain
    # → try source-name alias → category or Unknown

    # CN-1: function returns a domain or None.
    domain = normalize_domain(url)

    # CN-2: If the domain is in our catalogue, return its category.
    if domain:
        result = connection.execute("""
            SELECT outlets.source_type
            FROM domains
            JOIN outlets ON outlets.name = domains.outlet_name
            WHERE domains.domain = ?
        """, (domain.lower(),)).fetchone()

        if result:
            return result[0]

    # If the URL was missing/unusable or its domain was unknown, try the name.
    if source_name:
        alias_key = source_name.strip().casefold()
        result = connection.execute("""
            SELECT outlets.source_type
            FROM aliases
            JOIN outlets ON outlets.name = aliases.outlet_name
            WHERE aliases.alias_key = ?
        """, (alias_key,)).fetchone()

        if result:
            return result[0]

    # CN-3: Neither the domain nor name matched the catalogue.
    return "Unknown"


def main():
    # Create the data folder; SQLite creates the database file when connected.
    DATABASE_FILE.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(DATABASE_FILE) as connection:
        make_database(connection)

        # Example: known domain → category.
        category = classify_source(
            connection,
            "https://www.ansa.it/news/story",
            "ANSA",
        )
        print("ANSA example:", category)

        # Example: unknown source → Unknown.
        category = classify_source(
            connection,
            "https://unknown.example/story",
            "Mystery News",
        )
        print("Unknown example:", category)


if __name__ == "__main__":
    main()
