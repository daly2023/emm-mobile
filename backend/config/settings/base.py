"""Réglages communs à tous les environnements (voir docs/ARCHITECTURE.md §2 et §6)."""

from datetime import timedelta
from pathlib import Path

import environ

BASE_DIR = Path(__file__).resolve().parent.parent.parent

env = environ.Env()
environ.Env.read_env(BASE_DIR / ".env")

SECRET_KEY = env("SECRET_KEY", default="")
DEBUG = env.bool("DEBUG", default=False)
ALLOWED_HOSTS = env.list("ALLOWED_HOSTS", default=[])

INSTALLED_APPS = [
    # Serveur WebSocket : doit être en premier (remplace runserver par sa version temps réel)
    "daphne",
    # Back-office (doit être avant django.contrib.admin)
    "unfold",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Bibliothèques
    "corsheaders",
    "channels",
    "rest_framework",
    "rest_framework_simplejwt.token_blacklist",
    "django_filters",
    "drf_spectacular",
    # Apps EMM Mobile (lot 1)
    "apps.common",
    "apps.accounts",
    "apps.access",
    "apps.club",
    "apps.members",
    "apps.media",
    "apps.messaging",
    "apps.training",
    "apps.notifications",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

# --- Base de données ---------------------------------------------------------
DATABASES = {
    "default": env.db("DATABASE_URL", default="postgres://emm:emm@localhost:5432/emm"),
}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# --- Comptes et mots de passe (§6) -------------------------------------------
AUTH_USER_MODEL = "accounts.User"

# Argon2 en premier : c'est lui qui crée les nouvelles empreintes.
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
]

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
        "OPTIONS": {"user_attributes": ("username", "first_name", "last_name", "email")},
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 8},
    },
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# --- Langue et fuseau horaire ------------------------------------------------
LANGUAGE_CODE = "fr"
LANGUAGES = [("fr", "Français"), ("ar", "الدارجة")]
TIME_ZONE = "Africa/Tunis"
USE_I18N = True
USE_TZ = True

# --- Fichiers statiques ------------------------------------------------------
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

# --- API ---------------------------------------------------------------------
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        # JWT + refus des tokens d'un appareil déconnecté
        "apps.accounts.services.authentication.DeviceJWTAuthentication",
    ],
    "DEFAULT_THROTTLE_CLASSES": ["rest_framework.throttling.ScopedRateThrottle"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    # Format d'erreur unique : {"code", "message", "fields"} (§10.1)
    "EXCEPTION_HANDLER": "apps.common.api.exceptions.emm_exception_handler",
    # Limite du nombre de tentatives, contre les robots (§6.6)
    "DEFAULT_THROTTLE_RATES": {
        "auth_login": "10/min",
        "auth_register": "5/min",
        "auth_password": "5/min",
    },
}

SPECTACULAR_SETTINGS = {
    "TITLE": "EMM Mobile API",
    "VERSION": "0.1.0",
}

# --- Tokens JWT (§6 et §6.8) -------------------------------------------------
SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=15),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=30),
    "ROTATE_REFRESH_TOKENS": True,  # chaque renouvellement donne un nouveau refresh…
    "BLACKLIST_AFTER_ROTATION": True,  # … et l'ancien est mis sur liste noire
    "UPDATE_LAST_LOGIN": True,
    "USER_ID_FIELD": "id",
    "USER_ID_CLAIM": "user_id",
}

# --- Temps réel (chat) : Django Channels + Redis (§10.3) ---------------------
CHANNEL_LAYERS = {
    "default": {
        "BACKEND": "channels_redis.core.RedisChannelLayer",
        "CONFIG": {
            "hosts": [
                {
                    "address": env("REDIS_URL", default="redis://localhost:6379/0"),
                    # redis-py 8 coupe une lecture après 5 s par défaut, alors que
                    # channels_redis attend les messages par tranches de 5 s : sans ce
                    # réglage, « Timeout reading from localhost:6379 » quand le chat est calme.
                    "socket_timeout": 10,
                }
            ]
        },
    },
}

# --- E-mails (codes de vérification, mot de passe oublié) --------------------
# Développement : les e-mails s'affichent dans le terminal du serveur.
# Production : un fournisseur d'envoi (Brevo) sera branché ici.
EMAIL_BACKEND = env("EMAIL_BACKEND", default="django.core.mail.backends.console.EmailBackend")
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", default="EMM Mobile <noreply@localhost>")

# --- Connexion ---------------------------------------------------------------
LOGIN_MAX_FAILURES = 5  # échecs avant blocage temporaire
LOGIN_LOCK_MINUTES = 15

# --- Appels depuis l'app (CORS) : aucun par défaut, ouvert en développement ---
CORS_ALLOWED_ORIGINS = env.list("CORS_ALLOWED_ORIGINS", default=[])

# --- Back-office -------------------------------------------------------------
# Réservé à l'équipe technique (comptes avec « accès à l'administration Django »).
# En production : adresse secrète, et coupé par défaut (voir prod.py).
ADMIN_ENABLED = env.bool("ADMIN_ENABLED", default=True)
ADMIN_URL = env("ADMIN_URL", default="admin/")

UNFOLD = {
    "SITE_TITLE": "EMM Mobile",
    "SITE_HEADER": "EMM Mobile · Administration",
}

# --- Règles métier (§4) ------------------------------------------------------
EMM = {
    # Durée de validité des codes (minutes)
    "VERIFICATION_CODE_MINUTES": 10,
    "VERIFICATION_CODE_MAX_ATTEMPTS": 5,
    "RECOVERY_CODE_MINUTES": 15,
}
