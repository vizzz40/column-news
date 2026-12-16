import unittest
from pathlib import Path
from unittest.mock import patch

from media_classifier import classify_source, open_catalogue


CATALOGUE = Path(__file__).resolve().parents[1] / 'Catalogue.csv'


class ClassifySourceTests(unittest.TestCase):
    def setUp(self):
        catalogue = open_catalogue(CATALOGUE)
        self.db = catalogue.__enter__()
        self.addCleanup(catalogue.__exit__, None, None, None)

    def test_known_domains_and_domain_aliases(self):
        expected = {
            'https://news.ansa.it/story': 'Legacy Media',
            'https://www.ilpost.it/story': 'Digital Native',
            'https://www.youtube.com/watch?v=abc': 'Creator & Community',
            'https://youtu.be/abc': 'Creator & Community',
        }
        for url, category in expected.items():
            with self.subTest(url=url):
                self.assertEqual(classify_source(url, '', self.db), category)

    def test_domain_match_takes_precedence_over_source_name(self):
        self.assertEqual(classify_source('https://ansa.it/story', 'Il Post', self.db), 'Legacy Media')

    def test_missing_malformed_and_unmatched_urls_try_the_alias(self):
        for url in (None, '', 'https://', 'https://example.org/story'):
            with self.subTest(url=url):
                self.assertEqual(classify_source(url, '  agenzia   ansa ', self.db), 'Legacy Media')

    def test_google_news_wrapper_uses_real_publisher_name_without_network(self):
        with patch('requests.sessions.Session.send', side_effect=AssertionError('Unexpected network request')):
            self.assertEqual(
                classify_source('https://news.google.com/rss/articles/abc', 'Politico', self.db),
                'Digital Native',
            )

    def test_unknown_source_and_ambiguous_alias(self):
        self.assertEqual(classify_source('https://example.org/story', 'Unlisted Outlet', self.db), 'Unknown')
        self.db.execute('INSERT INTO outlet_keys VALUES (?, ?, ?, ?)', ('alias', 'ansa', 'other', 'Digital Native'))
        self.assertEqual(classify_source(None, 'ANSA', self.db), 'Unknown')

    def test_expanded_catalogue_loads_and_treats_institutions_as_unknown(self):
        wrapper = 'https://news.google.com/rss/articles/abc'
        with open_catalogue(CATALOGUE) as database:
            self.assertEqual(classify_source(wrapper, 'Reuters', database), 'Legacy Media')
            self.assertEqual(classify_source(wrapper, 'The White House (.gov)', database), 'Unknown')
            self.assertEqual(classify_source('https://whitehouse.gov/story', 'Reuters', database), 'Unknown')
