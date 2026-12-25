from django.contrib import admin
from django.db.models import QuerySet
from django.http import HttpRequest

from .models import Article, Category

admin.site.register(Category)


@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "author", "is_published")
    list_filter = ("is_published", "category")
    search_fields = ("title", "body")

    def has_delete_permission(
        self, request: HttpRequest, obj: Article | None = None
    ) -> bool:
        return False

    def get_queryset(self, request: HttpRequest) -> QuerySet[Article]:
        return super().get_queryset(request).filter(deleted_at=None)
