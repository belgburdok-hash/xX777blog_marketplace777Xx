from typing import ClassVar

from django.conf import settings
from django.db import models
from pgvector.django import VectorField


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)

    class Meta:
        ordering: ClassVar[list[str]] = ["name"]

    def __str__(self) -> str:
        return self.name


class Article(models.Model):
    title = models.CharField(max_length=200)
    image = models.ImageField(upload_to="covers/")
    deleted_at = models.DateTimeField(null=True, editable=False)
    body = models.TextField()
    category = models.ForeignKey(Category, on_delete=models.PROTECT)
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    is_published = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering: ClassVar[list[str]] = ["-created_at", "-id"]

    def __str__(self) -> str:
        return self.title


class Chunk(models.Model):
    article = models.ForeignKey(
        Article, on_delete=models.CASCADE, related_name="chunks"
    )
    text = models.TextField()
    embedding = VectorField()
