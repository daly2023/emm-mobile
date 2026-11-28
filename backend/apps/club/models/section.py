"""Section sportive : Football, Handball."""

from django.db import models

from apps.common.models import TimeStampedModel


class Section(TimeStampedModel):
    code = models.CharField(max_length=5, unique=True, help_text="Ex. FB, HB")
    name_fr = models.CharField("nom (fr)", max_length=50)
    name_ar = models.CharField("nom (darija)", max_length=50, blank=True)
    order = models.PositiveSmallIntegerField("ordre d'affichage", default=0)

    class Meta:
        verbose_name = "section"
        verbose_name_plural = "sections"
        ordering = ["order", "code"]

    def __str__(self) -> str:
        return self.name_fr
