"""Un joueur dans un groupe. Sert aussi de liste d'appel pour les séances (§4.5).

Un enfant sans compte est dans le groupe comme joueur ; ce sont ses parents qui
lisent les messages (voir Participant).
"""

from django.conf import settings
from django.db import models
from django.db.models import Q

from apps.common.models import TimeStampedModel


class GroupPlayer(TimeStampedModel):
    conversation = models.ForeignKey(
        "messaging.Conversation", on_delete=models.CASCADE, related_name="group_players"
    )
    player = models.ForeignKey(
        "members.Player", on_delete=models.CASCADE, related_name="group_memberships"
    )
    is_upgraded = models.BooleanField(
        "surclassé", default=False, help_text="Joueur d'une catégorie plus jeune."
    )
    added_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+"
    )
    left_at = models.DateTimeField("retiré le", null=True, blank=True)
    removed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
    )

    class Meta:
        verbose_name = "joueur du groupe"
        verbose_name_plural = "joueurs du groupe"
        constraints = [
            # Un joueur n'est présent qu'une fois dans un groupe (les anciens passages restent)
            models.UniqueConstraint(
                fields=["conversation", "player"],
                condition=Q(left_at__isnull=True),
                name="one_active_group_player",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.player} · {self.conversation}"
