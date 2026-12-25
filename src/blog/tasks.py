import logging
from smtplib import SMTPException
from typing import Any

from celery import Task, shared_task
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.db import transaction
from django.db.models.signals import post_save
from django.dispatch import receiver
from requests import RequestException

from .models import Article
from .repositories.articles import ChunkRepository
from .services.ai import AssistantService

logger = logging.getLogger(__name__)


@shared_task(autoretry_for=(SMTPException, OSError), retry_backoff=True, max_retries=5)
def mail_user(pk: int, reset: bool = False) -> None:
    user = get_user_model().objects.get(pk=pk)
    subject = "Регистрация в блоге"
    message = f"Добро пожаловать, {user.username}! Вы успешно зарегистрировались."
    if reset:
        subject = "Восстановление пароля"
        token = default_token_generator.make_token(user)
        message = f"Для смены пароля передайте uid={pk}, token={token} и новый password в POST {settings.ENV.site_url}/api/auth/reset/."
    send_mail(subject, message, settings.ENV.sender, [user.email])


@shared_task(
    autoretry_for=(RequestException,),
    retry_backoff=True,
    retry_backoff_max=120,
    max_retries=10,
)
def vectorize(pk: int, version: str, text: str) -> None:
    AssistantService().index_article(pk, version, text)


def enqueue(task: Task, *args: object) -> None:
    transaction.on_commit(lambda: task.delay(*args), robust=True)


@receiver(post_save, sender=Article)
def schedule(
    sender: type[Article], instance: Article, raw: bool, **kwargs: Any
) -> None:
    if raw:
        return
    ChunkRepository().clear(instance.pk)
    if not instance.deleted_at:
        enqueue(
            vectorize,
            instance.pk,
            instance.updated_at.isoformat(),
            instance.title + "\n" + instance.body,
        )
    logger.info("Article saved id=%s", instance.pk)
