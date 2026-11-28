"""Une conversation :
- un groupe de catégorie (créé par le coach) ;
- le canal « Administration ↔ membre du staff », créé automatiquement quand une personne
  reçoit un rôle staff : l'équipe admin peut contacter chaque coach ;
- un message privé.

Un groupe appartient à la CATÉGORIE et à la SAISON, jamais à un coach (§4.6.2) :
les droits viennent du rôle. Quand le coach part, le suivant récupère tout l'historique.
"""

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q

from apps.common.models import TimeStampedModel


class Conversation(TimeStampedModel):
    class Kind(models.TextChoices):
        GROUP = "group", "Groupe"
        STAFF = "staff", "Administration ↔ staff"
        DIRECT = "direct", "Message privé"

    class Status(models.TextChoices):
        ACTIVE = "active", "Actif"
        ARCHIVED = "archived", "Archivé (saison clôturée)"

    kind = models.CharField("type", max_length=10, choices=Kind.choices, default=Kind.GROUP)
    title = models.CharField("nom", max_length=80)
    section = models.ForeignKey("club.Section", on_delete=models.PROTECT, null=True, blank=True)
    category = models.ForeignKey(
        "club.Category", on_delete=models.PROTECT, null=True, blank=True, verbose_name="catégorie"
    )
    season = models.ForeignKey(
        "club.Season", on_delete=models.PROTECT, null=True, blank=True, verbose_name="saison"
    )
    status = models.CharField(
        "statut", max_length=10, choices=Status.choices, default=Status.ACTIVE
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
        verbose_name="créé par",
    )
    staff_member = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="admin_channels",
        verbose_name="membre du staff",
        help_text="Pour le canal Administration ↔ staff uniquement.",
    )

    class Meta:
        verbose_name = "conversation"
        verbose_name_plural = "conversations"
        ordering = ["-created_at"]
        constraints = [
            # Un seul canal avec l'administration par membre du staff
            models.UniqueConstraint(
                fields=["staff_member"],
                condition=Q(kind="staff"),
                name="one_admin_channel_per_staff",
            ),
        ]

    def __str__(self) -> str:
        return self.title

    def clean(self) -> None:
        super().clean()
        if self.kind == self.Kind.GROUP and not (self.category_id and self.season_id):
            raise ValidationError("Un groupe appartient à une catégorie et à une saison.")
        if self.kind == self.Kind.STAFF and not self.staff_member_id:
            raise ValidationError("Le canal avec l'administration concerne un membre du staff.")
        if self.category_id:
            self.section_id = self.category.section_id

    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)

    @property
    def is_read_only(self) -> bool:
        return self.status == self.Status.ARCHIVED or (
            self.season_id is not None and self.season.is_read_only
        )
