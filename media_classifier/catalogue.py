"""Load outlet domains and source aliases into an offline SQLite catalogue."""

import csv
import sqlite3
import unicodedata
from collections.abc import Iterator
from contextlib import closing, contextmanager
from pathlib import Path

from .domain import normalize_domain


SOURCE_TYPES = ('Legacy Media', 'Digital Native', 'Creator & Community')
REQUIRED_COLUMNS = {'canonical_name', 'source_type', 'canonical_domain', 'aliases'}
_INSTITUTIONAL_TYPE = 'Institutional / Government'


def alias_key(source_name: str | None) -> str:
    return ' '.join(unicodedata.normalize('NFKC', source_name or '').casefold().split())


@contextmanager
def open_catalogue(*csv_paths: Path) -> Iterator[sqlite3.Connection]:
    """Read the supplied CSVs once and close the catalogue after use."""
    with closing(sqlite3.connect(':memory:')) as database:
        database.execute('''
            CREATE TABLE outlet_keys (
                kind TEXT NOT NULL,
                lookup_key TEXT NOT NULL,
                outlet TEXT NOT NULL,
                source_type TEXT NOT NULL,
                PRIMARY KEY (kind, lookup_key, outlet, source_type)
            )
        ''')
        with database:
            for path in csv_paths:
                database.executemany('INSERT OR IGNORE INTO outlet_keys VALUES (?, ?, ?, ?)', _read_keys(path))
        yield database


def _read_keys(path: Path) -> Iterator[tuple[str, str, str, str]]:
    with path.open(encoding='utf-8-sig', newline='') as file:
        reader = csv.DictReader(file)
        if not REQUIRED_COLUMNS.issubset(reader.fieldnames or []):
            raise ValueError(f'{path.name} is missing required catalogue columns')

        for row in reader:
            outlet = alias_key(row['canonical_name'])
            source_type = (row['source_type'] or '').strip()
            domain = normalize_domain(row['canonical_domain'])
            if not outlet or source_type not in (*SOURCE_TYPES, _INSTITUTIONAL_TYPE) or not domain:
                raise ValueError(f'{path.name}, line {reader.line_num}: invalid name, type, or domain')
            if source_type == _INSTITUTIONAL_TYPE:
                # Preserve the match while limiting the result to the course categories.
                source_type = 'Unknown'

            yield 'domain', domain, outlet, source_type
            for alias in [row['canonical_name'], *(row['aliases'] or '').split(';')]:
                key = alias_key(alias)
                if key:
                    yield 'alias', key, outlet, source_type
                alias_domain = normalize_domain(alias)
                if alias_domain:
                    yield 'domain', alias_domain, outlet, source_type


def find_type(database: sqlite3.Connection, kind: str, key: str | None) -> str | None:
    if not key:
        return None
    # Multiple matching outlets make a key ambiguous, even if they share a type.
    result = database.execute('''
        SELECT CASE WHEN COUNT(*) = 1 THEN MIN(source_type) END
        FROM outlet_keys WHERE kind = ? AND lookup_key = ?
    ''', (kind, key)).fetchone()
    return result[0]
