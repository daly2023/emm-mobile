"""Module de l'app que l'on peut allumer ou éteindre (§5.7)."""

from django.db import models

from apps.common.models import TimeStampedModel


class Feature(TimeStampedModel):
    code = models.CharField(max_length=40, unique=True)
    name_fr = models.CharField("nom (fr)", max_length=100)
    name_ar = models.CharField("nom (darija)", max_length=100, blank=True)
    icon = models.CharField("icône", max_length=40, blank=True)
    enabled = models.BooleanField("allumée", default=True)
    min_app_version = models.CharField("version minimale de l'app", max_length=20, blank=True)

    class Meta:
        verbose_name = "fonctionnalité"
        verbose_name_plural = "fonctionnalités"
        ordering = ["code"]

    def __str__(self) -> str:
        return self.name_fr
