import sqlite3
import unittest
from pathlib import Path

from media_classifier.catalogue import create_tables, load_catalogue
from media_classifier.classifier import classify_source
from media_classifier.fetch_adapter import classify_article

CATALOGUE = Path(__file__).resolve().parents[1] / "Catalogue.csv"


class ClassifierTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        create_tables(self.connection)
        load_catalogue(self.connection, CATALOGUE)

    def tearDown(self):
        self.connection.close()

    def test_ansa_domain_returns_legacy_media(self):
        self.assertEqual(classify_source(self.connection, "https://www.ansa.it/story", ""), "Legacy Media")

    def test_il_post_domain_returns_digital_native(self):
        self.assertEqual(classify_source(self.connection, "https://ilpost.it/story", ""), "Digital Native")

    def test_youtube_short_domain_returns_creator_category(self):
        self.assertEqual(classify_source(self.connection, "https://youtu.be/video", ""), "Creator & Community")

    def test_www_domain_variant_is_normalized(self):
        self.assertEqual(classify_source(self.connection, "https://www.bbc.com/news", ""), "Legacy Media")

    def test_missing_url_uses_source_alias(self):
        self.assertEqual(classify_source(self.connection, None, "Agenzia ANSA"), "Legacy Media")

    def test_alias_match_ignores_case_and_repeated_spaces(self):
        self.assertEqual(classify_source(self.connection, None, "  agenzia   ansa "), "Legacy Media")

    def test_google_news_url_falls_back_to_publisher_alias(self):
        self.assertEqual(classify_source(self.connection, "https://news.google.com/rss/articles/x", "BBC News"), "Legacy Media")

    def test_domain_shaped_alias_matches_google_news_publisher_name(self):
        self.assertEqual(classify_source(self.connection, "https://news.google.com/rss/articles/x", "Bloomberg.com"), "Legacy Media")

    def test_unknown_domain_and_name_return_unknown(self):
        self.assertEqual(classify_source(self.connection, "https://unlisted.example/story", "Mystery News"), "Unknown")

    def test_missing_url_and_name_return_unknown(self):
        self.assertEqual(classify_source(self.connection, None, None), "Unknown")

    def test_malformed_url_uses_a_known_alias(self):
        self.assertEqual(classify_source(self.connection, "http://", "Agenzia ANSA"), "Legacy Media")

    def test_malformed_url_and_unknown_alias_do_not_crash(self):
        self.assertEqual(classify_source(self.connection, "http://", "Not in catalogue"), "Unknown")

    def test_institutional_source_is_unknown_pending_team_decision(self):
        self.assertEqual(classify_source(self.connection, "https://www.whitehouse.gov/briefing-room", "The White House"), "Unknown")

    def test_unexpired_cache_reuses_previous_result(self):
        first = classify_source(self.connection, "https://ansa.it/story", "ANSA", now=100, cache_ttl_seconds=20)
        self.connection.execute("UPDATE outlets SET source_type = 'Digital Native' WHERE name = 'ANSA'")
        self.connection.commit()
        second = classify_source(self.connection, "https://ansa.it/story", "ANSA", now=105, cache_ttl_seconds=20)
        self.assertEqual((first, second), ("Legacy Media", "Legacy Media"))

    def test_expired_cache_is_resolved_again(self):
        classify_source(self.connection, "https://ansa.it/story", "ANSA", now=100, cache_ttl_seconds=5)
        self.connection.execute("UPDATE outlets SET source_type = 'Digital Native' WHERE name = 'ANSA'")
        self.connection.commit()
        result = classify_source(self.connection, "https://ansa.it/story", "ANSA", now=106, cache_ttl_seconds=5)
        self.assertEqual(result, "Digital Native")

    def test_fetch_adapter_preserves_fields_and_adds_category(self):
        article = {"title": "Example", "source": "ANSA", "url": "https://ansa.it/x", "description": "Text"}
        self.assertEqual(classify_article(article, self.connection), {**article, "source_type": "Legacy Media"})


if __name__ == "__main__":
    unittest.main()
