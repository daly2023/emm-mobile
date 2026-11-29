"""Une notification du club pour UNE personne (écran 18 : « Notifications · Tout voir »).

- Visible sur l'Accueil, poussée en temps réel quand l'app est ouverte, et plus tard
  envoyée en notification push (Firebase) : un seul point d'entrée, `services.notify`.
- `ref` identifie l'événement (ex. la présence d'un joueur à une séance) : si l'événement
  change (le coach corrige « absent » en « malade »), la même notification est mise à jour
  au lieu d'en créer une deuxième.
"""

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone

from apps.common.models import TimeStampedModel


class Notification(TimeStampedModel):
    class Kind(models.TextChoices):
        ATTENDANCE = "attendance", "Présence"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
        verbose_name="destinataire",
    )
    kind = models.CharField("type", max_length=20, choices=Kind.choices)
    title = models.CharField("titre", max_length=120)
    body = models.CharField("texte", max_length=500)
    player = models.ForeignKey(
        "members.Player",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="+",
        verbose_name="joueur concerné",
    )
    ref = models.CharField("événement", max_length=120, blank=True)
    data = models.JSONField(
        "données", default=dict, blank=True, help_text="Pour ouvrir le bon écran dans l'app."
    )
    sent_at = models.DateTimeField("envoyée le", default=timezone.now)
    read_at = models.DateTimeField("lue le", null=True, blank=True)

    class Meta:
        verbose_name = "notification"
        verbose_name_plural = "notifications"
        ordering = ["-sent_at"]
        indexes = [models.Index(fields=["user", "-sent_at"])]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "ref"], condition=~Q(ref=""), name="one_notification_per_event"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.user} · {self.title}"

    @property
    def is_read(self) -> bool:
        return self.read_at is not None
