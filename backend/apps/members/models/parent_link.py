"""Lien entre un parent et son enfant joueur. Un parent peut avoir plusieurs enfants."""

from django.conf import settings
from django.db import models

from apps.common.models import TimeStampedModel


class Relation(models.TextChoices):
    FATHER = "pere", "Père"
    MOTHER = "mere", "Mère"
    GUARDIAN = "tuteur", "Tuteur"


class ParentLink(TimeStampedModel):
    class Status(models.TextChoices):
        PENDING = "pending", "En attente"
        APPROVED = "approved", "Approuvé"
        REJECTED = "rejected", "Refusé"

    parent = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="children_links"
    )
    player = models.ForeignKey(
        "members.Player",
        on_delete=models.CASCADE,
        related_name="parent_links",
        verbose_name="enfant",
    )
    relation = models.CharField("lien de parenté", max_length=10, choices=Relation.choices)
    status = models.CharField(
        "statut", max_length=10, choices=Status.choices, default=Status.PENDING
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
        verbose_name="validé par",
    )
    reviewed_at = models.DateTimeField("validé le", null=True, blank=True)

    class Meta:
        verbose_name = "lien parent"
        verbose_name_plural = "liens parents"
        constraints = [
            models.UniqueConstraint(fields=["parent", "player"], name="unique_parent_player"),
        ]

    def __str__(self) -> str:
        return f"{self.parent.get_full_name()} → {self.player} ({self.get_relation_display()})"
