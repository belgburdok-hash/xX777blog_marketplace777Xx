from typing import Any

from django.db.models import QuerySet
from django.http import FileResponse, Http404, HttpRequest
from drf_spectacular.utils import extend_schema
from rest_framework import generics, permissions
from rest_framework.parsers import JSONParser, MultiPartParser
from rest_framework.request import Request
from rest_framework.response import Response

from blog.models import Article, Category
from blog.pagination import ArticlePagination
from blog.serializers.articles import (
    ArticleDetailSerializer,
    ArticleSerializer,
    CategorySerializer,
)
from blog.serializers.query import Query
from blog.services.articles import ArticleService, CategoryService


def cover(request: HttpRequest, path: str) -> FileResponse:
    user = getattr(request, "jwt_user", None)
    article = ArticleService().cover(user.pk if user else None, path)
    if not article:
        raise Http404
    return FileResponse(
        article.image.open(),
        content_type={
            "png": "image/png",
            "jpg": "image/jpeg",
            "jpeg": "image/jpeg",
            "webp": "image/webp",
        }.get(path.split(".")[-1].lower(), "application/octet-stream"),
        as_attachment=False,
    )


class CategoryList(generics.ListCreateAPIView):
    serializer_class = CategorySerializer
    permission_classes = (permissions.IsAuthenticatedOrReadOnly,)

    def get_queryset(self) -> QuerySet[Category]:
        return CategoryService().list()

    def perform_create(self, serializer: CategorySerializer) -> None:
        serializer.instance = CategoryService().create(**serializer.validated_data)


class ArticleList(generics.ListCreateAPIView):
    pagination_class = ArticlePagination
    permission_classes = (permissions.IsAuthenticatedOrReadOnly,)
    parser_classes = (MultiPartParser,)

    def get_serializer_class(self) -> type[ArticleSerializer]:
        return (
            ArticleDetailSerializer
            if self.request.method == "POST"
            else ArticleSerializer
        )

    @extend_schema(parameters=[Query])
    def get(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        return super().get(request, *args, **kwargs)

    def get_queryset(self) -> QuerySet[Article]:
        params = Query(data=self.request.query_params)
        params.is_valid(raise_exception=True)
        return ArticleService().feed(**params.validated_data)

    def perform_create(self, serializer: ArticleDetailSerializer) -> None:
        serializer.instance = ArticleService().create(
            self.request.user, **serializer.validated_data
        )


class MyArticles(generics.ListAPIView):
    permission_classes = (permissions.IsAuthenticated,)
    serializer_class = ArticleSerializer
    pagination_class = ArticlePagination

    def get_queryset(self) -> QuerySet[Article]:
        return ArticleService().mine(self.request.user.pk)


class ArticleDetail(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = ArticleDetailSerializer
    permission_classes = (permissions.IsAuthenticatedOrReadOnly,)
    parser_classes = (MultiPartParser, JSONParser)

    def get_queryset(self) -> QuerySet[Article]:
        service = ArticleService()
        user = self.request.user
        if self.request.method in permissions.SAFE_METHODS:
            return service.visible(user.pk if user.is_authenticated else None)
        return service.mine(user.pk)

    def perform_destroy(self, instance: Article) -> None:
        try:
            ArticleService().archive(instance.pk, self.request.user.pk)
        except Article.DoesNotExist as exc:
            raise Http404 from exc

    def perform_update(self, serializer: ArticleDetailSerializer) -> None:
        try:
            serializer.instance = ArticleService().update(
                serializer.instance.pk,
                self.request.user.pk,
                **serializer.validated_data,
            )
        except Article.DoesNotExist as exc:
            raise Http404 from exc
