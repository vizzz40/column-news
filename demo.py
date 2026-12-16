import argparse
import json
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

from media_classifier import CachedClassifier, classify_fetched_articles, open_catalogue
from media_classifier.catalogue import SOURCE_TYPES


ROOT = Path(__file__).resolve().parent


def main() -> None:
    parser = argparse.ArgumentParser(description='Run the Publisher Type Classifier demo offline.')
    parser.add_argument('articles', nargs='?', type=Path, default=ROOT / 'examples' / 'fixture_articles.json')
    parser.add_argument('--catalogue', type=Path, default=ROOT / 'Catalogue.csv', help='Use a different catalogue CSV.')
    args = parser.parse_args()
    with args.articles.open(encoding='utf-8-sig') as file:
        articles = json.load(file)

    with open_catalogue(args.catalogue) as database:
        classifier = CachedClassifier(database)
        cases = (
            ('ANSA article via domain', 'https://www.ansa.it/abc', ''),
            ('Il Post article via domain', 'https://www.ilpost.it/abc', ''),
            ('YouTube short link via domain alias', 'https://youtu.be/abc', ''),
            ('Missing URL plus ANSA alias', '', 'Agenzia ANSA'),
            ('Unmatched domain and name', 'https://example.org/story', 'Unlisted Outlet'),
        )
        print(f'Publisher Type Classifier ({args.catalogue.name})')
        for label, url, source in cases:
            print(f'{label:<39} {classifier.classify(url, source)}')

        fetched = (SimpleNamespace(**row) for row in articles)
        classified = list(classify_fetched_articles(fetched, classifier))
        print('\nFetched records via source name')
        for name in ('BBC', 'The New York Times', 'Politico'):
            match = next((result for result in classified if result.article.source == name), None)
            if match is not None:
                print(f'{name:<39} {match.publisher_type}')

        counts = Counter(result.publisher_type for result in classified)
        print(f'\nCatalogue coverage on {len(articles)} supplied articles')
        for source_type in (*SOURCE_TYPES, 'Unknown'):
            print(f'{source_type:<39} {counts[source_type]}')
        matched = len(articles) - counts['Unknown']
        print(f'\nArticles assigned a category: {matched}/{len(articles)}')


if __name__ == '__main__':
    main()
