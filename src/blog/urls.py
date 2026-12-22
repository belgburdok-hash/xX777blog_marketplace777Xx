from django.urls import path
from django.views.decorators.csrf import ensure_csrf_cookie
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from . import auth, views

urlpatterns = [
    path("health/", views.health_check, name="health_check"),
    path("ready/", views.ready),
    path("auth/csrf/", views.csrf),
    path("auth/register/", auth.Register.as_view()),
    path("auth/login/", auth.Login.as_view()),
    path("auth/logout/", auth.Logout.as_view()),
    path("auth/forgot/", auth.Forgot.as_view()),
    path("auth/reset/", auth.Reset.as_view()),
    path("categories/", views.CategoryList.as_view(), name="categories"),
    path("articles/", views.ArticleList.as_view(), name="articles"),
    path("articles/mine/", views.MyArticles.as_view()),
    path("articles/<int:pk>/", views.ArticleDetail.as_view(), name="article-detail"),
    path("ask/", views.Ask.as_view()),
    path("media/<path:path>", views.cover),
    path("schema/", SpectacularAPIView.as_view(), name="schema"),
    path(
        "docs/", ensure_csrf_cookie(SpectacularSwaggerView.as_view(url_name="schema"))
    ),
]
