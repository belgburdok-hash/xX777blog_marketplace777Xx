from rest_framework import serializers


class Query(serializers.Serializer):
    category_id = serializers.IntegerField(
        required=False, min_value=1, max_value=2**63 - 1
    )
    search = serializers.CharField(required=False, allow_blank=True, max_length=256)


class Question(serializers.Serializer):
    question = serializers.CharField(max_length=1000)
