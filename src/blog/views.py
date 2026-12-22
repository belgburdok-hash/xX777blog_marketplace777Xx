import requests
from django.db import DatabaseError, connection, transaction
from django.db.models import Q
from django.http import FileResponse, Http404, JsonResponse
from django.middleware.csrf import get_token
from drf_spectacular.utils import extend_schema
from rest_framework import generics, permissions
from rest_framework.decorators import api_view
from rest_framework.pagination import PageNumberPagination
from rest_framework.parsers import JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle

from . import repositories, services
from .models import Article, Category
from .serializers import (
    ArticleDetailSerializer,
    ArticleSerializer,
    CategorySerializer,
    Query,
    Question,
)


def health_check(request):
    return JsonResponse({"status": "ok", "message": "Сервер блога работает"})


def ready(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except DatabaseError:
        return JsonResponse({"status": "unavailable"}, status=503)
    return JsonResponse({"status": "ready"})


@extend_schema(responses={200: dict})
@api_view(["GET"])
def csrf(request):
    return JsonResponse({"csrf": get_token(request)})


def cover(request, path):
    rows = repositories.published()
    if request.jwt_user:
        rows = Article.objects.filter(
            Q(is_published=True) | Q(author=request.jwt_user), deleted_at=None
        )
    article = rows.filter(image=path).first()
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
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = (permissions.IsAuthenticatedOrReadOnly,)


class ArticlePagination(PageNumberPagination):
    page_size = 10
    page_query_param = "page_number"
    page_size_query_param = "page_size"
    max_page_size = 50

    def get_page_number(self, request, paginator):
        return (
            request.query_params.get("page_number")
            or request.query_params.get("page")
            or 1
        )


class ArticleList(generics.ListCreateAPIView):
    pagination_class = ArticlePagination
    permission_classes = (permissions.IsAuthenticatedOrReadOnly,)
    parser_classes = (MultiPartParser,)

    def get_serializer_class(self):
        return (
            ArticleDetailSerializer
            if self.request.method == "POST"
            else ArticleSerializer
        )

    @extend_schema(parameters=[Query])
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        params = Query(data=self.request.query_params)
        params.is_valid(raise_exception=True)
        return repositories.feed(**params.validated_data)

    @transaction.atomic
    def perform_create(self, serializer):
        serializer.save(author=self.request.user)


class MyArticles(generics.ListAPIView):
    permission_classes = (permissions.IsAuthenticated,)
    serializer_class = ArticleSerializer
    pagination_class = ArticlePagination

    def get_queryset(self):
        return Article.objects.filter(
            author=self.request.user, deleted_at=None
        ).select_related("author", "category")


class ArticleDetail(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = ArticleDetailSerializer
    permission_classes = (permissions.IsAuthenticatedOrReadOnly,)
    parser_classes = (
        MultiPartParser,
        JSONParser,
    )

    def get_queryset(self):
        if not self.request.user.is_authenticated:
            return repositories.published()
        allowed = Q(author=self.request.user)
        if self.request.method in permissions.SAFE_METHODS:
            allowed |= Q(is_published=True)
        rows = Article.objects.filter(allowed, deleted_at=None)
        return (
            rows
            if self.request.method in permissions.SAFE_METHODS
            else rows.select_for_update()
        )

    @transaction.atomic
    def update(self, *args, **kwargs):
        return super().update(*args, **kwargs)

    @transaction.atomic
    def destroy(self, *args, **kwargs):
        return super().destroy(*args, **kwargs)

    @transaction.atomic
    def perform_destroy(self, instance):
        services.archive(instance)

    @transaction.atomic
    def perform_update(self, serializer):
        serializer.save()


class Ask(generics.GenericAPIView):
    serializer_class = Question
    throttle_classes = (UserRateThrottle,)

    @extend_schema(responses={200: dict})
    def post(self, request):
        data = self.get_serializer(data=request.data)
        data.is_valid(raise_exception=True)
        try:
            return Response(services.answer(data.validated_data["question"]))
        except requests.RequestException:
            return Response({"detail": "Модель пока недоступна"}, status=503)
