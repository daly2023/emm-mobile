"""Une séance du planning : entraînement, match ou réunion, pour un groupe.

Le groupe de chat sert aussi de groupe d'entraînement (§4.5) : la feuille d'appel contient
les joueurs du groupe, surclassés compris.
"""

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from apps.common.models import TimeStampedModel


class Session(TimeStampedModel):
    class Type(models.TextChoices):
        TRAINING = "training", "Entraînement"
        MATCH = "match", "Match"
        MEETING = "meeting", "Réunion"

    group = models.ForeignKey(
        "messaging.Conversation",
        on_delete=models.CASCADE,
        related_name="sessions",
        verbose_name="groupe",
        limit_choices_to={"kind": "group"},
    )
    season = models.ForeignKey(
        "club.Season", on_delete=models.PROTECT, related_name="sessions", verbose_name="saison"
    )
    type = models.CharField("type", max_length=10, choices=Type.choices, default=Type.TRAINING)
    starts_at = models.DateTimeField("début")
    ends_at = models.DateTimeField("fin", null=True, blank=True)
    location = models.CharField("lieu", max_length=120, blank=True)
    notes = models.TextField("remarque", blank=True, max_length=1000)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+"
    )

    class Meta:
        verbose_name = "séance"
        verbose_name_plural = "séances"
        ordering = ["-starts_at"]
        indexes = [models.Index(fields=["group", "starts_at"])]

    def __str__(self) -> str:
        return f"{self.get_type_display()} · {self.group} · {self.starts_at:%d/%m/%Y %H:%M}"

    def clean(self) -> None:
        super().clean()
        if self.group_id and self.group.kind != "group":
            raise ValidationError("Une séance concerne un groupe de catégorie.")
        if self.group_id and not self.season_id:
            self.season_id = self.group.season_id
        if self.ends_at and self.starts_at and self.ends_at <= self.starts_at:
            raise ValidationError({"ends_at": "La fin doit être après le début."})

    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)
