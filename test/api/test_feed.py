from django.contrib.auth import get_user_model
from django.test import TestCase

from blog.models import Article, Category


class BlogTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        author = get_user_model().objects.create_user(username="coach")
        cls.category = Category.objects.create(name="Спорт")
        data = {
            "author": author,
            "category": cls.category,
            "body": "Техника приседания",
        }
        cls.draft = Article.objects.create(title="План", **data)
        cls.post = Article.objects.create(title="Сила", is_published=True, **data)
        Article.objects.create(
            title="Обед",
            body="Рис",
            author=author,
            category=Category.objects.create(name="Еда"),
            is_published=True,
        )

    def test_draft_hidden(self):
        self.assertEqual(self.client.get("/api/articles/").json()["count"], 2)
        self.assertEqual(
            self.client.get(f"/api/articles/{self.draft.pk}/").status_code, 404
        )

    def test_detail(self):
        response = self.client.get(f"/api/articles/{self.post.pk}/")
        self.assertEqual(response.json()["body"], self.post.body)

    def test_search(self):
        result = self.client.get("/api/articles/", {"search": "приседание"}).json()
        self.assertEqual([item["id"] for item in result["results"]], [self.post.pk])

    def test_category(self):
        self.assertEqual(len(self.client.get("/api/categories/").json()), 2)
        result = self.client.get(
            "/api/articles/", {"category_id": self.category.pk}
        ).json()
        self.assertEqual(result["count"], 1)

    def test_invalid_category(self):
        self.assertEqual(
            self.client.get("/api/articles/?category_id=x").status_code, 400
        )

    def test_page(self):
        result = self.client.get("/api/articles/?page_size=1&page_number=2").json()
        self.assertEqual(result["results"][0]["id"], self.post.pk)

    def test_anonymous_cannot_publish(self):
        self.assertEqual(self.client.post("/api/articles/").status_code, 401)
