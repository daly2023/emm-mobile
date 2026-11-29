from django.conf import settings
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView


def admin_urlpatterns(enabled: bool, url: str) -> list:
    """Back-office Django : absent si coupé, sinon à l'adresse choisie (secrète en production)."""
    if not enabled:
        return []
    return [path(url.strip("/") + "/", admin.site.urls)]


urlpatterns = [
    *admin_urlpatterns(settings.ADMIN_ENABLED, settings.ADMIN_URL),
    # API de l'app mobile
    path("api/v1/", include("apps.accounts.urls")),
    path("api/v1/", include("apps.access.urls")),
    path("api/v1/", include("apps.messaging.urls")),
    path("api/v1/", include("apps.members.urls")),
    path("api/v1/", include("apps.club.urls")),
    path("api/v1/", include("apps.training.urls")),
    path("api/v1/", include("apps.notifications.urls")),
    # Schéma de l'API (sert à générer le client Flutter)
    path("api/schema/", SpectacularAPIView.as_view(), name="api-schema"),
]

if settings.DEBUG:
    # Documentation interactive de l'API, en développement seulement
    urlpatterns += [
        path("api/docs/", SpectacularSwaggerView.as_view(url_name="api-schema"), name="api-docs"),
    ]
