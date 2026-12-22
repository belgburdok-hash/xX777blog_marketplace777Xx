from io import BytesIO
from unittest.mock import patch

import pytest
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client
from PIL import Image

from . import services
from .models import Article, Category, Chunk

pytestmark = pytest.mark.django_db


@pytest.fixture
def logged(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    client = Client(enforce_csrf_checks=True)
    data = {
        "username": "coach",
        "password": "Plates!559012",
        "email": "test@example.com",
    }
    assert client.post("/api/auth/register/", data).status_code == 403
    client.defaults["HTTP_X_CSRFTOKEN"] = client.get("/api/auth/csrf/").json()["csrf"]
    assert client.post("/api/auth/register/", data).status_code == 201
    result = client.post("/api/auth/login/", data)
    assert result.cookies["access"]["httponly"]
    client.defaults["HTTP_X_CSRFTOKEN"] = result.json()["csrf"]
    return client


def test_publish(logged, django_capture_on_commit_callbacks):
    cat = logged.post("/api/categories/", {"name": "Спорт"}).json()
    payload = {"category_id": cat["id"], "title": "Жим", "body": "Пауза"}
    url = "/api/articles/"
    assert logged.post(url, payload).status_code == 400
    img = BytesIO()
    Image.new("RGB", (5, 5)).save(img, format="PNG")
    payload["image"] = SimpleUploadedFile("cover.png", img.getvalue(), "image/png")
    with (
        patch("blog.tasks.vectorize.delay") as task,
        django_capture_on_commit_callbacks(execute=True),
    ):
        res = logged.post(url, payload)
        assert res.status_code == 201, res.content
    task.assert_called_once()
    detail = f"{url}{res.json()['id']}/"
    assert Client().get(detail).status_code == 404
    assert logged.get(url + "mine/").json()["count"] == 1
    assert (
        logged.patch(
            detail, {"is_published": True}, content_type="application/json"
        ).status_code
        == 200
    )
    assert Client().get(detail).status_code == 200
    assert Client().get(res.json()["image"]).status_code == 200
    assert logged.delete(detail).status_code == 204
    assert Article.objects.get().deleted_at
    assert logged.get(detail).status_code == 404
    assert Client().get(res.json()["image"]).status_code == 404


def test_owner(logged):
    other = get_user_model().objects.create_user(username="other")
    post = Article.objects.create(
        title="x",
        author=other,
        category=Category.objects.create(name="a"),
        is_published=True,
    )
    assert logged.delete(f"/api/articles/{post.pk}/").status_code == 404
    assert logged.post("/api/auth/logout/").status_code == 204
    assert logged.get("/api/articles/mine/").status_code == 401


def test_rag(client):
    post = Article.objects.create(
        title="Жим",
        body="95 кг",
        author=get_user_model().objects.create_user(username="a"),
        category=Category.objects.create(name="a"),
        is_published=True,
    )
    with patch(
        "blog.services.ollama",
        return_value={"embeddings": [[1.0, 0.0]], "response": "95 кг"},
    ):
        services.index_article(post.pk, post.updated_at.isoformat(), post.body)
        result = client.post("/api/ask/", {"question": "Сколько?"})
        assert result.json()["sources"][0]["id"] == post.pk
        post.save()
        assert not Chunk.objects.exists()


def test_mail(django_capture_on_commit_callbacks, client, mailoutbox):
    with (
        patch("blog.tasks.mail_user.delay") as task,
        django_capture_on_commit_callbacks(execute=True),
    ):
        res = client.post(
            "/api/auth/register/",
            {"username": "john", "email": "a@example.org", "password": "Gym+8748931!"},
        )
    task.assert_called_once_with(res.json()["id"])
    from .tasks import mail_user

    mail_user(res.json()["id"])
    assert mailoutbox[0].to == ["a@example.org"]


def test_bad_token(client):
    client.cookies["access"] = "bad"
    assert client.get("/api/articles/mine/").status_code == 401


def test_password_reset(logged):
    from django.contrib.auth.tokens import default_token_generator

    user = get_user_model().objects.get(username="coach")
    token = default_token_generator.make_token(user)
    data = {"uid": user.pk, "token": token, "password": "Another-84930!"}
    assert logged.post("/api/auth/reset/", data).status_code == 204
    assert logged.post("/api/auth/reset/", data).status_code == 400
    assert logged.get("/api/articles/mine/").status_code == 401


def test_stale_job(client):
    post = Article.objects.create(
        title="Присед",
        body="День 1",
        author=get_user_model().objects.create_user(username="b"),
        category=Category.objects.create(name="b"),
        is_published=True,
    )
    old = post.updated_at.isoformat()
    services.archive(post)
    with patch("blog.services.embed") as embed:
        services.index_article(post.pk, old, post.body)
        embed.assert_not_called()
    assert client.post("/api/ask/", {"question": "Что?"}).json()["sources"] == []


def test_limit_and_neighbors(client):
    user = get_user_model().objects.create_user(username="reader")
    category = Category.objects.create(name="sport")
    Article.objects.bulk_create(
        [
            Article(
                author=user,
                category=category,
                title=str(i),
                body="Жим",
                is_published=True,
            )
            for i in range(52)
        ]
    )
    page = client.get("/api/articles/?page_size=500").json()
    assert len(page["results"]) == 50
    ids = [row["id"] for row in page["results"]]
    detail = client.get(f"/api/articles/{ids[1]}/").json()
    assert detail["previous_id"] == ids[0]
    assert detail["next_id"] == ids[2]


def test_ai_unavailable(client):
    from requests import ConnectionError

    with patch("blog.services.answer", side_effect=ConnectionError):
        assert client.post("/api/ask/", {"question": "Что?"}).status_code == 503
