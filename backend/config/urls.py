from django.conf import settings
from django.contrib import admin
from django.urls import path


def admin_urlpatterns(enabled: bool, url: str) -> list:
    """Back-office Django : absent si coupé, sinon à l'adresse choisie (secrète en production)."""
    if not enabled:
        return []
    return [path(url.strip("/") + "/", admin.site.urls)]


# Lot 1 : uniquement le back-office. L'API /api/v1/ arrive à l'étape 1.
urlpatterns = [
    *admin_urlpatterns(settings.ADMIN_ENABLED, settings.ADMIN_URL),
]
