"""Run a small offline demonstration using the checked-in catalogue."""
from pathlib import Path
import sqlite3

from .catalogue import create_tables, load_catalogue
from .classifier import classify_source

ROOT = Path(__file__).resolve().parents[1]
CATALOGUE = ROOT / "Catalogue.csv"
DATABASE = ROOT / "data" / "outlets.db"


def main() -> None:
    DATABASE.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DATABASE) as connection:
        create_tables(connection)
        load_catalogue(connection, CATALOGUE)
        examples = (
            ("https://www.ansa.it/news/story", "ANSA"),
            ("https://news.google.com/rss/articles/example", "BBC News"),
            ("https://youtu.be/example", "YouTube"),
            ("https://unknown.example/story", "Mystery News"),
        )
        for url, name in examples:
            print(f"{name}: {classify_source(connection, url, name)}")


if __name__ == "__main__":
    main()
