"""Connexion « Continuer avec Google / Apple »."""

from django.conf import settings
from django.db import models

from apps.common.models import TimeStampedModel


class SocialAccount(TimeStampedModel):
    class Provider(models.TextChoices):
        GOOGLE = "google", "Google"
        APPLE = "apple", "Apple"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="social_accounts"
    )
    provider = models.CharField("fournisseur", max_length=10, choices=Provider.choices)
    provider_uid = models.CharField("identifiant chez le fournisseur", max_length=255)
    email_from_provider = models.EmailField("e-mail fourni", blank=True)

    class Meta:
        verbose_name = "connexion Google / Apple"
        verbose_name_plural = "connexions Google / Apple"
        constraints = [
            models.UniqueConstraint(
                fields=["provider", "provider_uid"], name="unique_social_account"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.get_provider_display()} · {self.user}"
