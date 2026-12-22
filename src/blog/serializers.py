from rest_framework import serializers

from .models import Article, Category


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ("id", "name")


class ArticleSerializer(serializers.ModelSerializer):
    preview = serializers.SerializerMethodField()

    def get_preview(self, obj) -> str:
        return obj.body[:180]

    category_name = serializers.CharField(source="category.name", read_only=True)
    author_name = serializers.CharField(source="author.username", read_only=True)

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

    def get_previous_id(self, obj) -> int | None:
        from .repositories import adjacent

        return adjacent(obj, newer=True)

    def get_next_id(self, obj) -> int | None:
        from .repositories import adjacent

        return adjacent(obj, newer=False)

    category_id = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.all(), source="category"
    )
    image = serializers.ImageField(required=True)

    def validate_image(self, value):
        if value.size > 5 * 1024 * 1024 or value.image.format not in (
            "JPEG",
            "PNG",
            "WEBP",
        ):
            raise serializers.ValidationError("Нужен JPEG, PNG или WebP до 5 МБ")
        return value

    class Meta(ArticleSerializer.Meta):
        fields = ArticleSerializer.Meta.fields + ("body", "previous_id", "next_id")


class Query(serializers.Serializer):
    category_id = serializers.IntegerField(
        required=False, min_value=1, max_value=2**63 - 1
    )
    search = serializers.CharField(required=False, allow_blank=True, max_length=256)


class Question(serializers.Serializer):
    question = serializers.CharField(max_length=1000)
