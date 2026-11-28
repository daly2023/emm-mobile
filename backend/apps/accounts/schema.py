"""Déclare notre authentification à la documentation de l'API (bouton « Authorize »)."""

from drf_spectacular.contrib.rest_framework_simplejwt import SimpleJWTScheme


class DeviceJWTScheme(SimpleJWTScheme):
    target_class = "apps.accounts.services.authentication.DeviceJWTAuthentication"
    name = "jwtAuth"
