"""Saison : en préparation → en cours → clôturée (lecture seule).

Règles :
- une seule saison « en cours » et une seule « en préparation » à la fois ;
- une nouvelle saison ne peut pas naître « clôturée » : on clôture une saison qui a existé ;
- les saisons ne se chevauchent pas (la suivante commence après la fin de la précédente).
"""

from django.core.exceptions import ValidationError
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
            # La base refuse elle-même deux saisons « en cours » ou « en préparation ».
            models.UniqueConstraint(
                fields=["status"], condition=Q(status="current"), name="one_current_season"
            ),
            models.UniqueConstraint(
                fields=["status"], condition=Q(status="preparing"), name="one_preparing_season"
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

    def clean(self) -> None:
        super().clean()
        is_new = self._state.adding

        if is_new and self.status == self.Status.CLOSED:
            raise ValidationError(
                {"status": "Une nouvelle saison ne peut pas être créée « Clôturée »."}
            )

        others = Season.objects.exclude(pk=self.pk)
        if self.status == self.Status.CURRENT and others.filter(status=self.status).exists():
            raise ValidationError({"status": "Il y a déjà une saison en cours."})
        if self.status == self.Status.PREPARING and others.filter(status=self.status).exists():
            raise ValidationError({"status": "Il y a déjà une saison en préparation."})

        if self.start_date and self.end_date:
            if self.end_date <= self.start_date:
                raise ValidationError({"end_date": "La fin doit être après le début."})
            overlapping = others.filter(
                start_date__lte=self.end_date, end_date__gte=self.start_date
            ).first()
            if overlapping:
                raise ValidationError(
                    f"Ces dates chevauchent la saison {overlapping} "
                    f"({overlapping.start_date:%d/%m/%Y} – {overlapping.end_date:%d/%m/%Y})."
                )

    def save(self, *args, **kwargs):
        self.clean()  # les règles s'appliquent toujours, pas seulement dans l'admin
        super().save(*args, **kwargs)
