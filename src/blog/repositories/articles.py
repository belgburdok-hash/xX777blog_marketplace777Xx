from django.contrib.auth.models import User
from django.contrib.postgres.search import SearchVector
from django.db.models import Q, QuerySet
from pgvector.django import CosineDistance

from blog.enums import Relation
from blog.models import Article, Category, Chunk


class CategoryRepository:
    def all(self) -> QuerySet[Category]:
        return Category.objects.all()

    def create(self, name: str) -> Category:
        return Category.objects.create(name=name)


class ArticleRepository:
    def active(self) -> QuerySet[Article]:
        return Article.objects.filter(deleted_at=None)

    def visible(self, user_id: int | None) -> QuerySet[Article]:
        allowed = Q(is_published=True)
        if user_id is not None:
            allowed |= Q(author_id=user_id)
        return self.active().filter(allowed)

    def owned(self, user_id: int) -> QuerySet[Article]:
        return self.active().filter(author_id=user_id)

    def cover(self, user_id: int | None, path: str) -> Article | None:
        return self.visible(user_id).filter(image=path).first()

    def for_edit(self, pk: int, owner_id: int) -> Article:
        return self.owned(owner_id).select_for_update().get(pk=pk)

    def create(self, author: User, **fields: object) -> Article:
        return Article.objects.create(author=author, **fields)

    def save(self, article: Article) -> None:
        article.save()

    def current(self, pk: int, version: str, *, lock: bool = False) -> bool:
        rows = self.active().filter(pk=pk, updated_at=version)
        if lock:
            rows = rows.select_for_update()
        return rows.exists()

    def published(self) -> QuerySet[Article]:
        return self.visible(None)

    def feed(
        self, category_id: int | None = None, search: str = ""
    ) -> QuerySet[Article]:
        rows = self.published()
        if category_id:
            rows = rows.filter(category_id=category_id)
        if search:
            vector = SearchVector("title", "body", config="russian")
            rows = rows.annotate(document=vector).filter(document=search)
        return rows.select_related(Relation.CATEGORY, Relation.AUTHOR)

    def adjacent(self, article: Article, *, newer: bool) -> int | None:
        if not article.is_published:
            return None
        rows = self.published().values_list("pk", flat=True)
        date = article.created_at
        if newer:
            return (
                rows.filter(
                    Q(created_at__gt=date) | Q(created_at=date, pk__gt=article.pk)
                )
                .order_by("created_at", "id")
                .first()
            )
        return rows.filter(
            Q(created_at__lt=date) | Q(created_at=date, pk__lt=article.pk)
        ).first()


class ChunkRepository:
    def public(self) -> QuerySet[Chunk]:
        return Chunk.objects.filter(article__in=ArticleRepository().published())

    def nearest(self, vector: list[float]) -> QuerySet[Chunk]:
        return (
            self.public()
            .select_related("article")
            .order_by(CosineDistance("embedding", vector))[:4]
        )

    def clear(self, article_id: int) -> None:
        Chunk.objects.filter(article_id=article_id).delete()

    def replace(self, article_id: int, chunks: list[Chunk]) -> None:
        self.clear(article_id)
        Chunk.objects.bulk_create(chunks)
