"""Appareil connecté : notifications push et déconnexion à distance.

Chaque connexion crée un appareil. Ses tokens portent son identifiant (`device_id`) :
le déconnecter à distance coupe immédiatement tous ses tokens.
"""

from django.conf import settings
from django.db import models

from apps.common.models import TimeStampedModel


class Device(TimeStampedModel):
    class Platform(models.TextChoices):
        ANDROID = "android", "Android"
        IOS = "ios", "iOS"
        WEB = "web", "Navigateur (tests)"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="devices"
    )
    name = models.CharField("nom", max_length=100, blank=True)
    platform = models.CharField("plateforme", max_length=10, choices=Platform.choices)
    app_version = models.CharField("version de l'app", max_length=20, blank=True)
    push_token = models.CharField("jeton de notification", max_length=255, blank=True)
    last_seen_at = models.DateTimeField("vu le", null=True, blank=True)
    last_ip = models.GenericIPAddressField("dernière adresse IP", null=True, blank=True)
    refresh_jti = models.CharField(max_length=64, blank=True, editable=False)
    revoked_at = models.DateTimeField("déconnecté le", null=True, blank=True)

    class Meta:
        verbose_name = "appareil"
        verbose_name_plural = "appareils"

    def __str__(self) -> str:
        return f"{self.name or self.get_platform_display()} · {self.user}"

    @property
    def is_revoked(self) -> bool:
        return self.revoked_at is not None
