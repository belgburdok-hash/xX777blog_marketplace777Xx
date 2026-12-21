from django.contrib.postgres.search import SearchVector
from django.http import JsonResponse
from rest_framework import generics
from rest_framework.exceptions import ValidationError
from rest_framework.pagination import PageNumberPagination

from .models import Article, Category
from .serializers import ArticleDetailSerializer, ArticleSerializer, CategorySerializer


def health_check(request):
    return JsonResponse({"status": "ok", "message": "Сервер блога работает"})


class CategoryList(generics.ListAPIView):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer


class ArticlePagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = "page_size"
    max_page_size = 50


class ArticleList(generics.ListAPIView):
    serializer_class = ArticleSerializer
    pagination_class = ArticlePagination

    def get_queryset(self):
        articles = Article.objects.filter(is_published=True)
        params = self.request.query_params
        if "category_id" in params:
            try:
                category_id = int(params["category_id"])
                if not 1 <= category_id < 2**63:
                    raise ValueError
            except ValueError:
                raise ValidationError({"category_id": "Укажи положительный ID категории."})
            articles = articles.filter(category_id=category_id)

        search = params.get("search", "").strip()
        if search:
            vector = SearchVector("title", "body", config="russian")
            articles = articles.annotate(document=vector).filter(document=search)
        return articles


class ArticleDetail(generics.RetrieveAPIView):
    queryset = Article.objects.filter(is_published=True)
    serializer_class = ArticleDetailSerializer
