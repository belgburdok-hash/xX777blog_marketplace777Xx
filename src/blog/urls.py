from django.urls import path
from django.views.decorators.csrf import ensure_csrf_cookie
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from .views import ai, articles, auth, system

urlpatterns = [
    path("ready/", system.ready),
    path("auth/csrf/", system.csrf),
    path("auth/register/", auth.Register.as_view()),
    path("auth/login/", auth.Login.as_view()),
    path("auth/logout/", auth.Logout.as_view()),
    path("auth/forgot/", auth.Forgot.as_view()),
    path("auth/reset/", auth.Reset.as_view()),
    path("categories/", articles.CategoryList.as_view(), name="categories"),
    path("articles/", articles.ArticleList.as_view(), name="articles"),
    path("articles/mine/", articles.MyArticles.as_view()),
    path("articles/<int:pk>/", articles.ArticleDetail.as_view(), name="article-detail"),
    path("ask/", ai.Ask.as_view()),
    path("media/<path:path>", articles.cover),
    path("schema/", SpectacularAPIView.as_view(), name="schema"),
    path(
        "docs/", ensure_csrf_cookie(SpectacularSwaggerView.as_view(url_name="schema"))
    ),
]
