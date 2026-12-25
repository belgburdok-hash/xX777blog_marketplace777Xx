from typing import Any

from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers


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

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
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


class LogoutData(serializers.Serializer):
    pass
