"""Saison : en préparation → en cours → clôturée (lecture seule). Une seule saison en cours."""

from django.db import models
from django.db.models import F, Q

from apps.common.models import TimeStampedModel


class Season(TimeStampedModel):
    class Status(models.TextChoices):
        PREPARING = "preparing", "En préparation"
        CURRENT = "current", "En cours"
        CLOSED = "closed", "Clôturée"

    name = models.CharField("nom", max_length=20, unique=True, help_text="Ex. 2026-27")
    start_date = models.DateField("début")
    end_date = models.DateField("fin")
    status = models.CharField(
        "état", max_length=10, choices=Status.choices, default=Status.PREPARING
    )

    class Meta:
        verbose_name = "saison"
        verbose_name_plural = "saisons"
        ordering = ["-start_date"]
        constraints = [
            # La base refuse elle-même deux saisons « en cours » en même temps.
            models.UniqueConstraint(
                fields=["status"], condition=Q(status="current"), name="one_current_season"
            ),
            models.CheckConstraint(
                condition=Q(end_date__gt=F("start_date")), name="season_end_after_start"
            ),
        ]

    def __str__(self) -> str:
        return self.name

    @classmethod
    def get_current(cls) -> "Season | None":
        return cls.objects.filter(status=cls.Status.CURRENT).first()

    @property
    def is_read_only(self) -> bool:
        return self.status == self.Status.CLOSED
