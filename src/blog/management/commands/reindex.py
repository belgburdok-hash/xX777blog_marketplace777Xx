from typing import Any

from django.core.management.base import BaseCommand

from blog.repositories.articles import ArticleRepository
from blog.tasks import vectorize


class Command(BaseCommand):
    help = "Rebuild embeddings via RabbitMQ"

    def handle(self, *args: Any, **kwargs: Any) -> None:
        count = 0
        for article in ArticleRepository().active().iterator():
            vectorize.delay(
                article.pk,
                article.updated_at.isoformat(),
                article.title + "\n" + article.body,
            )
            count += 1
        self.stdout.write(f"Queued {count} articles")
