"""Attach publisher types to fetched articles while preserving the original records."""

from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from typing import Generic, Protocol, TypeVar

from .classifier import CachedClassifier


class ArticleInput(Protocol):
    """Read-only fields used by the classifier from UNFAKE's frozen Article."""

    @property
    def url(self) -> str: ...

    @property
    def source(self) -> str: ...


ArticleT = TypeVar('ArticleT', bound=ArticleInput)


@dataclass(frozen=True)
class ClassifiedArticle(Generic[ArticleT]):
    article: ArticleT
    publisher_type: str


def classify_fetched_articles(
    articles: Iterable[ArticleT], classifier: CachedClassifier,
) -> Iterator[ClassifiedArticle[ArticleT]]:
    """Yield the original articles in order with their publisher types alongside."""
    for article in articles:
        yield ClassifiedArticle(article, classifier.classify(article.url, article.source))
