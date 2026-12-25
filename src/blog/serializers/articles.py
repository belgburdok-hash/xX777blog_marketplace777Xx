from django.core.files.uploadedfile import UploadedFile
from rest_framework import serializers

from blog.enums import MAX_COVER_BYTES, ImageFormat, Relation
from blog.models import Article, Category
from blog.services.articles import ArticleService, CategoryService


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ("id", "name")


class ArticleSerializer(serializers.ModelSerializer):
    preview = serializers.SerializerMethodField()

    def get_preview(self, obj: Article) -> str:
        return obj.body[:180]

    category_name = serializers.CharField(
        source=f"{Relation.CATEGORY}.name", read_only=True
    )
    author_name = serializers.CharField(
        source=f"{Relation.AUTHOR}.username", read_only=True
    )

    class Meta:
        model = Article
        fields: tuple[str, ...] = (
            "id",
            "title",
            "category_id",
            "category_name",
            "preview",
            "author_id",
            "author_name",
            "image",
            "created_at",
            "updated_at",
            "is_published",
        )


class ArticleDetailSerializer(ArticleSerializer):
    previous_id = serializers.SerializerMethodField()
    next_id = serializers.SerializerMethodField()

    def get_previous_id(self, obj: Article) -> int | None:
        return ArticleService().neighbor(obj, newer=True)

    def get_next_id(self, obj: Article) -> int | None:
        return ArticleService().neighbor(obj, newer=False)

    category_id = serializers.PrimaryKeyRelatedField(
        queryset=CategoryService().list(), source=Relation.CATEGORY.value
    )
    image = serializers.ImageField(required=True)

    def validate_image(self, value: UploadedFile) -> UploadedFile:
        image = getattr(value, "image", None)
        if (
            value.size is None
            or value.size > MAX_COVER_BYTES
            or getattr(image, "format", None) not in ImageFormat
        ):
            raise serializers.ValidationError("Нужен JPEG, PNG или WebP до 5 МБ")
        return value

    class Meta(ArticleSerializer.Meta):
        fields = ArticleSerializer.Meta.fields + ("body", "previous_id", "next_id")
