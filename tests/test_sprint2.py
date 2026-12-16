import unittest
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from media_classifier import CachedClassifier, classify_fetched_articles, open_catalogue


CATALOGUE = Path(__file__).resolve().parents[1] / 'Catalogue.csv'
WRAPPER = 'https://news.google.com/rss/articles/abc'


class CacheTests(unittest.TestCase):
    def setUp(self):
        catalogue = open_catalogue(CATALOGUE)
        self.database = catalogue.__enter__()
        self.addCleanup(catalogue.__exit__, None, None, None)
        self.now = 0.0
        self.classifier = CachedClassifier(self.database, ttl_seconds=10, max_entries=2, clock=lambda: self.now)

    def test_equivalent_urls_reuse_the_result_until_expiry(self):
        self.assertEqual(self.classifier.classify('https://www.ansa.it/one', 'ANSA'), 'Legacy Media')
        self.database.execute("UPDATE outlet_keys SET source_type = 'Digital Native' WHERE outlet = 'ansa'")

        self.now = 9.0
        self.assertEqual(self.classifier.classify('https://news.ansa.it/two', ' ansa '), 'Legacy Media')
        self.now = 10.0
        self.assertEqual(self.classifier.classify('https://ansa.it/three', 'ANSA'), 'Digital Native')

    def test_wrapper_urls_use_separate_cache_entries_for_different_sources(self):
        self.assertEqual(self.classifier.classify(WRAPPER, 'BBC'), 'Legacy Media')
        self.assertEqual(self.classifier.classify(WRAPPER, 'Politico'), 'Digital Native')

    def test_capacity_evicts_the_least_recently_used_result(self):
        self.classifier.classify(WRAPPER, 'ANSA')
        self.classifier.classify(WRAPPER, 'Politico')
        self.classifier.classify(WRAPPER, 'ANSA')
        self.classifier.classify(WRAPPER, 'Unlisted Outlet')
        self.database.execute("UPDATE outlet_keys SET source_type = 'Creator & Community'")

        self.assertEqual(self.classifier.classify(WRAPPER, 'ANSA'), 'Legacy Media')
        self.assertEqual(self.classifier.classify(WRAPPER, 'Politico'), 'Creator & Community')


@dataclass(frozen=True)
class FetchedArticle:
    """The fields from UNFAKE's frozen Article model used in this offline fixture."""

    title: str
    source: str
    query_origin: str
    published_at: datetime | None = None
    url: str = ''
    description: str | None = None
    content: str | None = None


class FetchIntegrationTests(unittest.TestCase):
    def test_fetch_results_expose_publisher_type_and_preserve_every_article_field(self):
        known = FetchedArticle(
            'Example headline', 'BBC', 'example search', datetime(2026, 12, 1, tzinfo=timezone.utc),
            WRAPPER, 'Example description', 'Example content',
        )
        unknown = FetchedArticle('Another headline', 'Unlisted Outlet', 'example search')
        fetched_articles = [known, unknown]

        with open_catalogue(CATALOGUE) as database:
            results = list(classify_fetched_articles(fetched_articles, CachedClassifier(database)))

        self.assertEqual([result.publisher_type for result in results], ['Legacy Media', 'Unknown'])
        self.assertIs(results[0].article, known)
        self.assertIs(results[1].article, unknown)
