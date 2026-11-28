"""La demande d'être joueur (§6.2), pour soi-même ou pour son enfant.

- Pour soi : le code est l'ID membre du compte.
- Pour un enfant : un profil enfant est créé dans le compte du parent, avec SON propre code.
Le coach ajoute ce code dans son groupe → la demande est acceptée (services.accept_request).
"""

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q

from apps.accounts.services.identifiers import generate_member_code
from apps.accounts.validators.names import normalize_name
from apps.common.models import TimeStampedModel

from .parent_link import Relation


class PlayerRequest(TimeStampedModel):
    class Status(models.TextChoices):
        PENDING = "pending", "En attente"
        ACCEPTED = "accepted", "Acceptée"
        REJECTED = "rejected", "Refusée"
        CANCELLED = "cancelled", "Annulée"

    class DecidedVia(models.TextChoices):
        COACH_GROUP = "coach_group", "Ajout par le coach dans son groupe"
        ADMIN = "admin", "Décision de l'admin"

    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="player_requests",
        verbose_name="demandée par",
    )
    for_self = models.BooleanField(
        "pour soi-même", help_text="Coché = « c'est moi », décoché = « c'est mon enfant »."
    )
    first_name = models.CharField("prénom", max_length=60)
    last_name = models.CharField("nom", max_length=60)
    birth_date = models.DateField("date de naissance")
    section = models.ForeignKey("club.Section", on_delete=models.PROTECT)
    relation = models.CharField(
        "lien de parenté", max_length=10, choices=Relation.choices, blank=True
    )
    code = models.CharField("ID membre", max_length=10, help_text="Le code à donner au coach.")

    status = models.CharField(
        "statut", max_length=10, choices=Status.choices, default=Status.PENDING
    )
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
        verbose_name="décidée par",
    )
    decided_via = models.CharField(
        "décidée via", max_length=15, choices=DecidedVia.choices, blank=True
    )
    decided_at = models.DateTimeField("décidée le", null=True, blank=True)
    reject_reason = models.CharField("motif du refus", max_length=255, blank=True)
    player = models.ForeignKey(
        "members.Player",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="requests",
        verbose_name="joueur créé",
    )

    class Meta:
        verbose_name = "demande de joueur"
        verbose_name_plural = "demandes de joueur"
        ordering = ["-created_at"]
        constraints = [
            # Une seule demande en attente « pour soi » par compte
            models.UniqueConstraint(
                fields=["requested_by"],
                condition=Q(status="pending", for_self=True),
                name="one_pending_self_request",
            ),
            # Un code ne vise qu'une seule demande en attente
            models.UniqueConstraint(
                fields=["code"], condition=Q(status="pending"), name="unique_pending_code"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.first_name} {self.last_name} · {self.get_status_display()}"

    def clean(self) -> None:
        super().clean()
        self.first_name = normalize_name(self.first_name)
        self.last_name = normalize_name(self.last_name)
        if not self.for_self and not self.relation:
            raise ValidationError({"relation": "Indique le lien de parenté avec l'enfant."})
        if self.for_self:
            self.relation = ""

    def save(self, *args, **kwargs):
        self.clean()
        if not self.code:
            if self.for_self:
                self.code = self.requested_by.member_code
            else:
                self.code = generate_member_code()
        super().save(*args, **kwargs)
