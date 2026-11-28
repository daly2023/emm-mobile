"""Vérifie le token d'accès à l'ouverture de la connexion WebSocket.

Mêmes règles que l'API : token JWT valide, compte actif, appareil pas déconnecté à distance.
"""

from urllib.parse import parse_qs

from channels.db import database_sync_to_async
from django.contrib.auth.models import AnonymousUser
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError

from apps.accounts.services.authentication import DeviceJWTAuthentication


@database_sync_to_async
def _user_for(raw_token: str):
    auth = DeviceJWTAuthentication()
    try:
        validated = auth.get_validated_token(raw_token.encode())
        user = auth.get_user(validated)
    except (InvalidToken, TokenError):
        return AnonymousUser()
    return user if user.is_active else AnonymousUser()


class JwtQueryAuthMiddleware:
    """Lit `?token=` dans l'adresse de connexion et place la personne dans scope["user"]."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        token = parse_qs(scope.get("query_string", b"").decode()).get("token", [None])[0]
        scope["user"] = await _user_for(token) if token else AnonymousUser()
        return await self.app(scope, receive, send)
