from django.http import HttpRequest, JsonResponse
from django.middleware.csrf import get_token
from drf_spectacular.utils import extend_schema
from rest_framework.decorators import api_view
from rest_framework.request import Request

from blog.repositories.system import database_ready


def ready(request: HttpRequest) -> JsonResponse:
    if not database_ready():
        return JsonResponse({"status": "unavailable"}, status=503)
    return JsonResponse({"status": "ready"})


@extend_schema(responses={200: dict})
@api_view(["GET"])
def csrf(request: Request) -> JsonResponse:
    return JsonResponse({"csrf": get_token(request)})
