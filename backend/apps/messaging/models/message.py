"""Un message dans une conversation (§4.6).

V1 : texte. Les photos, fichiers et vocaux (V1.1) s'ajouteront avec `kind` et une pièce jointe.
Un message n'est jamais vraiment effacé : `deleted_at` le masque (traçabilité des signalements).
"""

from django.conf import settings
from django.db import models

from apps.common.models import TimeStampedModel


class Message(TimeStampedModel):
    class Kind(models.TextChoices):
        TEXT = "text", "Texte"
        SYSTEM = "system", "Information automatique"

    conversation = models.ForeignKey(
        "messaging.Conversation", on_delete=models.CASCADE, related_name="messages"
    )
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="messages_sent",
        verbose_name="expéditeur",
    )
    kind = models.CharField("type", max_length=10, choices=Kind.choices, default=Kind.TEXT)
    body = models.TextField("texte", max_length=4000)
    is_important = models.BooleanField("message important", default=False)
    edited_at = models.DateTimeField("modifié le", null=True, blank=True)
    deleted_at = models.DateTimeField("supprimé le", null=True, blank=True)

    class Meta:
        verbose_name = "message"
        verbose_name_plural = "messages"
        ordering = ["created_at"]
        indexes = [models.Index(fields=["conversation", "created_at"])]

    def __str__(self) -> str:
        return f"{self.sender} · {self.body[:40]}"
