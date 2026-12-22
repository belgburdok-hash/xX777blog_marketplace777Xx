from datetime import timedelta

import jwt
from django.conf import settings
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import default_token_generator
from django.middleware.csrf import get_token, rotate_token
from django.utils import timezone
from django.utils.crypto import constant_time_compare
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from drf_spectacular.utils import extend_schema
from rest_framework import generics, serializers
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle

from .tasks import enqueue, mail_user

User = get_user_model()


class JWTMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.jwt_user = None
        token = request.COOKIES.get("access")
        if token:
            try:
                payload = jwt.decode(
                    token,
                    settings.SECRET_KEY,
                    algorithms=["HS256"],
                    options={"require": ["exp", "sub"]},
                )
                user = User.objects.get(pk=int(payload["sub"]), is_active=True)
                if constant_time_compare(
                    user.get_session_auth_hash(), payload["session"]
                ):
                    request.jwt_user = user
            except jwt.InvalidTokenError, User.DoesNotExist, KeyError, ValueError:
                pass
        return self.get_response(request)


class LoginData(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(
        write_only=True, trim_whitespace=False, max_length=256
    )


class Registration(serializers.ModelSerializer):
    email = serializers.EmailField(required=True)
    password = serializers.CharField(
        write_only=True, trim_whitespace=False, max_length=256
    )

    class Meta:
        model = User
        fields = ("username", "email", "password")

    def validate(self, attrs):
        validate_password(
            attrs["password"], User(username=attrs["username"], email=attrs["email"])
        )
        return attrs


class ForgotData(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    email = serializers.EmailField()


class ResetData(serializers.Serializer):
    uid = serializers.IntegerField(min_value=1, max_value=2**63 - 1)
    token = serializers.CharField()
    password = serializers.CharField(
        write_only=True, trim_whitespace=False, max_length=256
    )


@method_decorator(csrf_protect, name="dispatch")
class AuthView(generics.GenericAPIView):
    authentication_classes = ()
    throttle_classes = (AnonRateThrottle,)
    serializer_class = LoginData

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return self.perform(request, serializer.validated_data)


@extend_schema(responses={201: dict})
class Register(AuthView):
    serializer_class = Registration

    def perform(self, request, data):
        user = User.objects.create_user(**data)
        enqueue(mail_user, user.pk)
        return Response({"id": user.pk, "username": user.username}, status=201)


@extend_schema(responses={200: dict})
class Login(AuthView):
    def perform(self, request, data):
        user = authenticate(request, **data)
        if not user:
            raise AuthenticationFailed("Ошибка входа")
        rotate_token(request)
        token = jwt.encode(
            {
                "sub": str(user.pk),
                "session": user.get_session_auth_hash(),
                "exp": timezone.now() + timedelta(hours=1),
            },
            settings.SECRET_KEY,
            algorithm="HS256",
        )
        response = Response({"id": user.pk, "csrf": get_token(request)})
        response.set_cookie(
            "access",
            token,
            max_age=3600,
            httponly=True,
            secure=settings.ENV.secure_cookies,
            samesite="Lax",
        )
        return response


@extend_schema(responses={202: None})
class Forgot(AuthView):
    serializer_class = ForgotData

    def perform(self, request, data):
        user = User.objects.filter(
            username=data["username"], email__iexact=data["email"], is_active=True
        ).first()
        if user:
            enqueue(mail_user, user.pk, True)
        return Response(status=202)


@extend_schema(responses={204: None})
class Reset(AuthView):
    serializer_class = ResetData

    def perform(self, request, data):
        user = User.objects.filter(pk=data["uid"], is_active=True).first()
        if not default_token_generator.check_token(user, data["token"]):
            raise serializers.ValidationError("Ссылка недействительна")
        from django.core.exceptions import ValidationError

        try:
            validate_password(data["password"], user)
        except ValidationError as exc:
            raise serializers.ValidationError(exc.messages)
        user.set_password(data["password"])
        user.save()
        return Response(status=204)


class LogoutData(serializers.Serializer):
    pass


@extend_schema(responses={204: None})
class Logout(AuthView):
    serializer_class = LogoutData

    def post(self, request):
        response = Response(status=204)
        response.delete_cookie("access")
        return response
