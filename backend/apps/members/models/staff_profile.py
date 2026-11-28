"""Fiche de présentation d'un membre du staff. Ses droits viennent de ses affectations."""

from django.conf import settings
from django.db import models

from apps.common.models import TimeStampedModel


class StaffProfile(TimeStampedModel):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="staff_profile"
    )
    title = models.CharField("titre", max_length=80, help_text="Ex. Entraîneur des gardiens")
    bio = models.TextField(blank=True)
    photo = models.ForeignKey(
        "media.MediaAsset", on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )

    class Meta:
        verbose_name = "profil staff"
        verbose_name_plural = "profils staff"

    def __str__(self) -> str:
        return f"{self.user.get_full_name()} · {self.title}"
