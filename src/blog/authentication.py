from rest_framework.authentication import BaseAuthentication, SessionAuthentication


class CookieAuth(BaseAuthentication):
    def authenticate(self, request):
        if request.jwt_user:
            SessionAuthentication().enforce_csrf(request)
            return request.jwt_user, None
        return None

    def authenticate_header(self, request):
        return "Cookie"
