import requests
from drf_spectacular.utils import extend_schema
from rest_framework import generics
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle

from blog.serializers.query import Question
from blog.services.ai import AssistantService


class Ask(generics.GenericAPIView):
    serializer_class = Question
    throttle_classes = (UserRateThrottle,)

    @extend_schema(responses={200: dict})
    def post(self, request: Request) -> Response:
        data = self.get_serializer(data=request.data)
        data.is_valid(raise_exception=True)
        try:
            return Response(AssistantService().answer(data.validated_data["question"]))
        except requests.RequestException:
            return Response({"detail": "Модель пока недоступна"}, status=503)
