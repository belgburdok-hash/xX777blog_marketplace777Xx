from typing import Any

from django.conf import settings
from django.core.exceptions import ValidationError
from django.middleware.csrf import get_token, rotate_token
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from drf_spectacular.utils import extend_schema
from rest_framework import generics, serializers
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle

from blog.serializers.auth import (
    ForgotData,
    LoginData,
    LogoutData,
    Registration,
    ResetData,
)
from blog.services.auth import ACCESS_TTL, AuthService


@method_decorator(csrf_protect, name="dispatch")
class AuthView(generics.GenericAPIView):
    authentication_classes = ()
    throttle_classes = (AnonRateThrottle,)
    serializer_class: type[serializers.Serializer] = LoginData

    def post(self, request: Request) -> Response:
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return self.perform(request, serializer.validated_data)

    def perform(self, request: Request, data: dict[str, Any]) -> Response:
        raise NotImplementedError


@extend_schema(responses={201: dict})
class Register(AuthView):
    serializer_class = Registration

    def perform(self, request: Request, data: dict[str, Any]) -> Response:
        user = AuthService().register(**data)
        return Response({"id": user.pk, "username": user.username}, status=201)


@extend_schema(responses={200: dict})
class Login(AuthView):
    def perform(self, request: Request, data: dict[str, Any]) -> Response:
        service = AuthService()
        user = service.login(request, **data)
        if not user:
            raise AuthenticationFailed("Ошибка входа")
        rotate_token(request)
        response = Response({"id": user.pk, "csrf": get_token(request)})
        response.set_cookie(
            "access",
            service.issue_token(user),
            max_age=int(ACCESS_TTL.total_seconds()),
            httponly=True,
            secure=settings.ENV.secure_cookies,
            samesite="Lax",
        )
        return response


@extend_schema(responses={202: None})
class Forgot(AuthView):
    serializer_class = ForgotData

    def perform(self, request: Request, data: dict[str, Any]) -> Response:
        AuthService().forgot(**data)
        return Response(status=202)


@extend_schema(responses={204: None})
class Reset(AuthView):
    serializer_class = ResetData

    def perform(self, request: Request, data: dict[str, Any]) -> Response:
        try:
            AuthService().reset(**data)
        except ValidationError as exc:
            raise serializers.ValidationError(exc.messages) from exc
        return Response(status=204)


@extend_schema(responses={204: None})
class Logout(AuthView):
    serializer_class = LogoutData

    def perform(self, request: Request, data: dict[str, Any]) -> Response:
        response = Response(status=204)
        response.delete_cookie("access")
        return response
