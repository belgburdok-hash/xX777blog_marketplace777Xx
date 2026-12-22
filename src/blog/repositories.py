from django.contrib.postgres.search import SearchVector
from pgvector.django import CosineDistance

from .models import Article, Chunk


def published():
    return Article.objects.filter(is_published=True, deleted_at=None)


def feed(category_id=None, search=""):
    rows = published()
    if category_id:
        rows = rows.filter(category_id=category_id)
    if search:
        vector = SearchVector("title", "body", config="russian")
        rows = rows.annotate(document=vector).filter(document=search)
    return rows.select_related("category", "author")


def nearest(vector):
    return (
        Chunk.objects.filter(article__in=published())
        .select_related("article")
        .order_by(CosineDistance("embedding", vector))[:4]
    )


def adjacent(article, newer):
    from django.db.models import Q

    if not article.is_published:
        return None
    rows = published().values_list("pk", flat=True)
    date = article.created_at
    if newer:
        return (
            rows.filter(Q(created_at__gt=date) | Q(created_at=date, pk__gt=article.pk))
            .order_by("created_at", "id")
            .first()
        )
    return rows.filter(
        Q(created_at__lt=date) | Q(created_at=date, pk__lt=article.pk)
    ).first()
