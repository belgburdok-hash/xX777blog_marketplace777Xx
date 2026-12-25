from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import QuerySet
from django.utils import timezone

from blog.enums import Relation
from blog.models import Article, Category
from blog.repositories.articles import ArticleRepository, CategoryRepository


class CategoryService:
    def __init__(self) -> None:
        self.categories = CategoryRepository()

    def list(self) -> QuerySet[Category]:
        return self.categories.all()

    def create(self, name: str) -> Category:
        return self.categories.create(name)


class ArticleService:
    def __init__(self, repository: ArticleRepository | None = None) -> None:
        self.articles = repository if repository is not None else ArticleRepository()

    def feed(
        self, category_id: int | None = None, search: str = ""
    ) -> QuerySet[Article]:
        return self.articles.feed(category_id, search)

    def mine(self, user_id: int) -> QuerySet[Article]:
        return self.articles.owned(user_id).select_related(
            Relation.AUTHOR, Relation.CATEGORY
        )

    def visible(self, user_id: int | None) -> QuerySet[Article]:
        return self.articles.visible(user_id).select_related(
            Relation.AUTHOR, Relation.CATEGORY
        )

    def cover(self, user_id: int | None, path: str) -> Article | None:
        return self.articles.cover(user_id, path)

    def neighbor(self, article: Article, *, newer: bool) -> int | None:
        return self.articles.adjacent(article, newer=newer)

    @transaction.atomic
    def create(self, author: User, **fields: object) -> Article:
        return self.articles.create(author, **fields)

    @transaction.atomic
    def update(self, pk: int, owner_id: int, **changes: object) -> Article:
        # После ожидания блокировки берём свежую версию, чтобы PATCH не затёр чужие изменения.
        article = self.articles.for_edit(pk, owner_id)
        for field, value in changes.items():
            setattr(article, field, value)
        self.articles.save(article)
        return article

    @transaction.atomic
    def archive(self, pk: int, owner_id: int) -> None:
        article = self.articles.for_edit(pk, owner_id)
        article.deleted_at = timezone.now()
        article.is_published = False
        self.articles.save(article)
