"""Réglages des tests automatiques (pytest)."""

from .base import *  # noqa: F401,F403

DEBUG = False
SECRET_KEY = "tests-uniquement-cle-assez-longue-pour-signer-les-jwt"
ALLOWED_HOSTS = ["testserver"]

# Temps réel en mémoire pendant les tests (pas besoin de Redis)
CHANNEL_LAYERS = {"default": {"BACKEND": "channels.layers.InMemoryChannelLayer"}}

# Les tests enchaînent beaucoup d'inscriptions et de connexions : limites relevées.
REST_FRAMEWORK = {
    **REST_FRAMEWORK,  # noqa: F405
    "DEFAULT_THROTTLE_RATES": {
        "auth_login": "1000/min",
        "auth_register": "1000/min",
        "auth_password": "1000/min",
    },
}
