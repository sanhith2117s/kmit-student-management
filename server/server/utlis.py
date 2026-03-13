from ninja.security import HttpBearer
from django.conf import settings


class Auth(HttpBearer):
    def authenticate(self, request, token):
        if token == settings.AUTH_TOKEN:
            return token
        return None