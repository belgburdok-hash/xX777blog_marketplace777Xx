from django.contrib.auth.models import User
from rest_framework.authentication import BaseAuthentication, SessionAuthentication
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.permissions import SAFE_METHODS
from rest_framework.request import Request


class CookieAuth(BaseAuthentication):
    def authenticate(self, request: Request) -> tuple[User, None] | None:
        if request.jwt_user:
            SessionAuthentication().enforce_csrf(request)
            return request.jwt_user, None
        if request.invalid_token and request.method not in SAFE_METHODS:
            raise AuthenticationFailed("Сессия истекла. Войдите снова.")
        return None

    def authenticate_header(self, request: Request) -> str:
        return "Cookie"
