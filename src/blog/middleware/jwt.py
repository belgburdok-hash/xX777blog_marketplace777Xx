from collections.abc import Callable
from typing import cast

import jwt
from django.contrib.auth.models import User
from django.http import HttpRequest, HttpResponse

from blog.services.auth import AuthService


class BlogRequest(HttpRequest):
    jwt_user: User | None
    invalid_token: bool


class JWTMiddleware:
    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        req = cast(BlogRequest, request)
        req.jwt_user = None
        req.invalid_token = False
        token = req.COOKIES.get("access")
        if token:
            try:
                req.jwt_user = AuthService().resolve_token(token)
            except jwt.InvalidTokenError:
                # Публичное чтение доступно гостям. Решение об отказе принимает DRF.
                req.invalid_token = True
        return self.get_response(req)
