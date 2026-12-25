from drf_spectacular.extensions import OpenApiAuthenticationExtension
from drf_spectacular.openapi import AutoSchema


class CookieScheme(OpenApiAuthenticationExtension):
    target_class = "blog.authentication.CookieAuth"
    name = "cookieJWT"

    def get_security_definition(self, auto_schema: AutoSchema) -> dict[str, str]:
        return {"type": "apiKey", "in": "cookie", "name": "access"}
