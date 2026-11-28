"""Réglages des tests automatiques (pytest)."""

from .base import *  # noqa: F401,F403

DEBUG = False
SECRET_KEY = "tests-uniquement"
ALLOWED_HOSTS = ["testserver"]
