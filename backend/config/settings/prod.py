"""Réglages de production (serveur Hetzner). Complétés à l'étape de déploiement (§12)."""

from django.core.exceptions import ImproperlyConfigured

from .base import *  # noqa: F401,F403
from .base import env

DEBUG = False
SECRET_KEY = env("SECRET_KEY")  # obligatoire : erreur au démarrage s'il manque
ALLOWED_HOSTS = env.list("ALLOWED_HOSTS")

# Back-office Django : coupé par défaut en production. Pour l'ouvrir, il faut
# ADMIN_ENABLED=True ET une adresse secrète ADMIN_URL (jamais « admin/ »).
ADMIN_ENABLED = env.bool("ADMIN_ENABLED", default=False)
ADMIN_URL = env("ADMIN_URL", default="")
if ADMIN_ENABLED and ADMIN_URL.strip("/") in ("", "admin"):
    raise ImproperlyConfigured("En production, ADMIN_URL doit être une adresse secrète.")

SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 60 * 60 * 24 * 30
SECURE_CONTENT_TYPE_NOSNIFF = True
