"""Une personne qui lit la conversation : le joueur lui-même, ou un parent pour son enfant.

Le staff n'a pas besoin d'être participant pour accéder au groupe : ses droits viennent
de son rôle (§4.6.2). Une ligne est créée pour lui à sa première lecture (accusés de lecture).
"""

from django.conf import settings
from django.db import models
from django.db.models import Q

from apps.common.models import TimeStampedModel


class Participant(TimeStampedModel):
    class Role(models.TextChoices):
        STAFF = "staff", "Staff"
        PLAYER = "player", "Joueur"
        PARENT = "parent", "Parent"

    conversation = models.ForeignKey(
        "messaging.Conversation", on_delete=models.CASCADE, related_name="participants"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="participations"
    )
    member_role = models.CharField("rôle", max_length=10, choices=Role.choices)
    player = models.ForeignKey(
        "members.Player",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="+",
        help_text="Le joueur concerné (lui-même, ou l'enfant pour un parent).",
    )
    left_at = models.DateTimeField("parti le", null=True, blank=True)
    last_read_at = models.DateTimeField("dernière lecture", null=True, blank=True)
    muted_until = models.DateTimeField("en sourdine jusqu'au", null=True, blank=True)

    class Meta:
        verbose_name = "participant"
        verbose_name_plural = "participants"
        constraints = [
            models.UniqueConstraint(
                fields=["conversation", "user", "player"],
                condition=Q(left_at__isnull=True),
                name="one_active_participant",
            ),
        ]

    def __str__(self) -> str:
        return (
            f"{self.user.get_full_name()} ({self.get_member_role_display()}) · {self.conversation}"
        )
