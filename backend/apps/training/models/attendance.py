"""La présence d'un joueur à une séance, remplie à la main par le coach (pas de QR).

P présent · R retard · M malade · A absent. Une seule ligne par joueur et par séance.
"""

from django.conf import settings
from django.db import models

from apps.common.models import TimeStampedModel


class Attendance(TimeStampedModel):
    class Status(models.TextChoices):
        PRESENT = "P", "Présent"
        LATE = "R", "Retard"
        SICK = "M", "Malade"
        ABSENT = "A", "Absent"

    session = models.ForeignKey(
        "training.Session",
        on_delete=models.CASCADE,
        related_name="attendances",
        verbose_name="séance",
    )
    player = models.ForeignKey(
        "members.Player",
        on_delete=models.CASCADE,
        related_name="attendances",
        verbose_name="joueur",
    )
    status = models.CharField("présence", max_length=1, choices=Status.choices)
    justified = models.BooleanField("absence justifiée", default=False)
    note = models.CharField("note", max_length=255, blank=True)
    marked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+"
    )
    marked_at = models.DateTimeField("noté le", auto_now=True)

    class Meta:
        verbose_name = "présence"
        verbose_name_plural = "présences"
        constraints = [
            models.UniqueConstraint(
                fields=["session", "player"], name="one_attendance_per_session"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.player} · {self.get_status_display()}"
