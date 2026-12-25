from datetime import timedelta

import jwt
from django.conf import settings
from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import default_token_generator
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import HttpRequest
from django.utils import timezone
from django.utils.crypto import constant_time_compare

from blog.repositories.users import UserRepository
from blog.tasks import enqueue, mail_user

ACCESS_TTL = timedelta(hours=1)


class AuthService:
    def __init__(self) -> None:
        self.users = UserRepository()

    @transaction.atomic
    def register(self, username: str, email: str, password: str) -> User:
        user = self.users.create(username, email, password)
        enqueue(mail_user, user.pk)
        return user

    def login(self, request: HttpRequest, username: str, password: str) -> User | None:
        return authenticate(request, username=username, password=password)

    def issue_token(self, user: User) -> str:
        return jwt.encode(
            {
                "sub": str(user.pk),
                "session": user.get_session_auth_hash(),
                "exp": timezone.now() + ACCESS_TTL,
            },
            settings.SECRET_KEY,
            algorithm="HS256",
        )

    def resolve_token(self, token: str) -> User:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=["HS256"],
            options={"require": ["exp", "sub", "session"]},
        )
        subject = payload["sub"]
        if (
            not isinstance(subject, str)
            or not subject.isascii()
            or not subject.isdigit()
            or len(subject) > 19
            or int(subject) > 2**63 - 1
        ):
            raise jwt.InvalidTokenError("Некорректный ID")
        user = self.users.active(int(subject))
        session = payload["session"]
        if (
            user is None
            or not isinstance(session, str)
            or not constant_time_compare(user.get_session_auth_hash(), session)
        ):
            raise jwt.InvalidTokenError("Сессия недействительна")
        return user

    def forgot(self, username: str, email: str) -> None:
        user = self.users.find(username, email)
        if user:
            enqueue(mail_user, user.pk, True)

    @transaction.atomic
    def reset(self, uid: int, token: str, password: str) -> None:
        user = self.users.active(uid, lock=True)
        if not user or not default_token_generator.check_token(user, token):
            raise ValidationError("Ссылка недействительна")
        validate_password(password, user)
        self.users.change_password(user, password)
