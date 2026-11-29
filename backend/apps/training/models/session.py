"""Une séance du planning : entraînement, match ou réunion, pour un groupe.

Le groupe de chat sert aussi de groupe d'entraînement (§4.5) : la feuille d'appel contient
les joueurs du groupe, surclassés compris.
"""

from datetime import timedelta

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from apps.common.models import TimeStampedModel

DEFAULT_DURATION = timedelta(minutes=90)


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
        if self.starts_at and not self.ends_at:
            self.ends_at = self.starts_at + DEFAULT_DURATION
        if self.ends_at and self.starts_at and self.ends_at <= self.starts_at:
            raise ValidationError({"ends_at": "La fin doit être après le début."})
        if self.group_id and self.starts_at:
            other = self.overlapping(self.group, self.starts_at, self.ends_at, exclude=self.pk)
            if other:
                raise ValidationError(other.overlap_message())

    @property
    def effective_end(self):
        return self.ends_at or self.starts_at + DEFAULT_DURATION

    @classmethod
    def overlapping(cls, group, starts_at, ends_at, *, exclude=None) -> "Session | None":
        """Une séance du même groupe qui chevauche ce créneau : il n'y a qu'une séance à la fois.
        Une séance peut commencer exactement à l'heure où la précédente se termine."""
        ends_at = ends_at or starts_at + DEFAULT_DURATION
        candidates = cls.objects.filter(
            group=group,
            starts_at__lt=ends_at,
            starts_at__gt=starts_at - timedelta(days=1),
        ).exclude(pk=exclude)
        for session in candidates.order_by("starts_at"):
            if session.effective_end > starts_at:
                return session
        return None

    def overlap_message(self) -> str:
        start = timezone.localtime(self.starts_at)
        end = timezone.localtime(self.effective_end)
        return (
            f"Une séance est déjà prévue le {start:%d/%m} de {start:%H:%M} à {end:%H:%M} "
            f"({self.get_type_display().lower()}). La suivante peut commencer "
            f"à partir de {end:%H:%M}."
        )

    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)
