from django.core.management.base import BaseCommand

from blog.models import Article
from blog.tasks import vectorize


class Command(BaseCommand):
    help = "Rebuild embeddings via RabbitMQ"

    def handle(self, *args, **kwargs):
        count = 0
        for article in Article.objects.filter(deleted_at=None).iterator():
            vectorize.delay(
                article.pk,
                article.updated_at.isoformat(),
                article.title + "\n" + article.body,
            )
            count += 1
        self.stdout.write(f"Queued {count} articles")
