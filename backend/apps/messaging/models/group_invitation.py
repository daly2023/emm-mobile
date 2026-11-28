"""Proposition envoyée à un supporter SANS demande de joueur (§6.3, point 4) :
« Le coach U13 veut t'ajouter comme joueur. Accepter ? »
Une faute de frappe ne transforme donc jamais un inconnu en joueur sans son accord.
"""

from django.conf import settings
from django.db import models
from django.db.models import Q

from apps.common.models import TimeStampedModel


class GroupInvitation(TimeStampedModel):
    class Status(models.TextChoices):
        PENDING = "pending", "En attente"
        ACCEPTED = "accepted", "Acceptée"
        DECLINED = "declined", "Refusée"

    conversation = models.ForeignKey(
        "messaging.Conversation", on_delete=models.CASCADE, related_name="invitations"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="group_invitations"
    )
    invited_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+"
    )
    status = models.CharField(
        "statut", max_length=10, choices=Status.choices, default=Status.PENDING
    )
    decided_at = models.DateTimeField("décidée le", null=True, blank=True)

    class Meta:
        verbose_name = "proposition d'ajout"
        verbose_name_plural = "propositions d'ajout"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["conversation", "user"],
                condition=Q(status="pending"),
                name="one_pending_invitation",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.user.get_full_name()} → {self.conversation} ({self.get_status_display()})"
