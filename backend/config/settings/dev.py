"""Réglages de développement, sur le PC."""

from .base import *  # noqa: F401,F403
from .base import env

DEBUG = env.bool("DEBUG", default=True)
SECRET_KEY = env("SECRET_KEY", default="dev-uniquement-ne-pas-utiliser-en-production")
ALLOWED_HOSTS = env.list("ALLOWED_HOSTS", default=["localhost", "127.0.0.1", "10.0.2.2"])

# L'app Flutter lancée dans Chrome tourne sur localhost avec un port au hasard :
# on l'autorise à appeler l'API, en développement uniquement.
CORS_ALLOWED_ORIGIN_REGEXES = [r"^http://(localhost|127\.0\.0\.1)(:\d+)?$"]
