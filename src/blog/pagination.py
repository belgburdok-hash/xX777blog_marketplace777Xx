from django.core.paginator import Paginator
from rest_framework.pagination import PageNumberPagination
from rest_framework.request import Request

from blog.models import Article


class ArticlePagination(PageNumberPagination):
    page_size = 10
    page_query_param = "page_number"
    page_size_query_param = "page_size"
    max_page_size = 50

    def get_page_number(
        self, request: Request, paginator: Paginator[Article]
    ) -> str | int:
        return (
            request.query_params.get("page_number")
            or request.query_params.get("page")
            or 1
        )
