import unittest

from media_classifier import normalize_domain


class NormalizeDomainTests(unittest.TestCase):
    def test_equivalent_urls_share_an_ansa_key(self):
        urls = (
            'https://www.ansa.it/articolo',
            ' HTTP://WWW.ANSA.IT.:80/articolo?ref=feed#titolo ',
            'ansa.it/?link=https://example.com',
        )
        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(normalize_domain(url), 'ansa.it')

    def test_extracts_keys_for_other_outlets(self):
        expected_domains = {
            '//www.ilpost.it/articolo': 'ilpost.it',
            'https://m.youtube.com/watch?v=example': 'youtube.com',
            'https://news.bbc.co.uk/story': 'bbc.co.uk',
            'https://www.bücher.de/artikel': 'xn--bcher-kva.de',
            'https://alice.blogspot.com/post': 'alice.blogspot.com',
            'https://bob.blogspot.com/post': 'bob.blogspot.com',
            'https://yoursite.it/article': 'yoursite.it',
        }
        for url, expected in expected_domains.items():
            with self.subTest(url=url):
                self.assertEqual(normalize_domain(url), expected)

    def test_unusable_inputs_leave_the_alias_fallback_available(self):
        unusable = (
            None,
            '',
            '/article',
            'http://',
            'https://www.an\nsa.it',
            'https://www.ansa.it:bad',
            'https://user@www.ansa.it',
            'ftp://www.ansa.it/article',
            'https://127.0.0.1/article',
            'https://[::1]/article',
            'https://co.uk/',
            'https://news.invalid/',
            'https://www.ansa..it/',
        )
        for url in unusable:
            with self.subTest(url=url):
                self.assertIsNone(normalize_domain(url))

    def test_google_news_links_leave_publisher_lookup_to_the_source_name(self):
        self.assertIsNone(normalize_domain('https://news.google.com/rss/articles/example'))
        self.assertIsNone(normalize_domain('https://NEWS.GOOGLE.COM./articles/example'))
        self.assertEqual(normalize_domain('https://www.google.com/search'), 'google.com')
