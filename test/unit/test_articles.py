from unittest.mock import create_autospec

from blog.repositories.articles import ArticleRepository
from blog.services.articles import ArticleService


def test_feed_forwards_filters() -> None:
    repo = create_autospec(ArticleRepository, instance=True)
    service = ArticleService(repo)
    assert service.feed(3, "жим") is repo.feed.return_value
    repo.feed.assert_called_once_with(3, "жим")
