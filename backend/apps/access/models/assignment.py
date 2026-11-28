"""Affectation : un rôle donné à une personne, sur un périmètre (section, catégorie, saison)."""

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from django.utils import timezone

from apps.common.models import TimeStampedModel

from .permission import Permission
from .role import Role


class AssignmentQuerySet(models.QuerySet):
    def active(self, on=None):
        """Affectations valides ce jour-là, dans la saison en cours ou permanentes."""
        on = on or timezone.localdate()
        return self.filter(
            Q(valid_from__isnull=True) | Q(valid_from__lte=on),
            Q(valid_to__isnull=True) | Q(valid_to__gte=on),
            Q(season__isnull=True) | Q(season__status="current"),
            role__is_active=True,
        )


class Assignment(TimeStampedModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="assignments",
        verbose_name="personne",
    )
    role = models.ForeignKey(
        Role, on_delete=models.PROTECT, related_name="assignments", verbose_name="rôle"
    )
    section = models.ForeignKey(
        "club.Section",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        help_text="Vide = toutes les sections.",
    )
    category = models.ForeignKey(
        "club.Category",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        verbose_name="catégorie",
        help_text="Vide = toute la section.",
    )
    season = models.ForeignKey(
        "club.Season",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        verbose_name="saison",
        help_text="Vide = permanent.",
    )
    valid_from = models.DateField("à partir du", null=True, blank=True)
    valid_to = models.DateField("jusqu'au", null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
        verbose_name="attribué par",
    )

    objects = AssignmentQuerySet.as_manager()

    class Meta:
        verbose_name = "affectation"
        verbose_name_plural = "affectations"

    def __str__(self) -> str:
        scope = self.category or self.section or "club"
        return f"{self.user.get_full_name()} · {self.role} · {scope}"

    def clean(self) -> None:
        super().clean()
        if self.category_id and not self.section_id:
            self.section_id = self.category.section_id
        if self.category_id and self.category.section_id != self.section_id:
            raise ValidationError({"category": "Cette catégorie n'appartient pas à la section."})

        scope = self.role.scope_type if self.role_id else None
        if scope == Role.ScopeType.CLUB and (self.section_id or self.category_id):
            raise ValidationError("Ce rôle couvre le club entier : ni section ni catégorie.")
        if scope == Role.ScopeType.SECTION and (not self.section_id or self.category_id):
            raise ValidationError("Ce rôle demande une section, sans catégorie.")
        if scope == Role.ScopeType.CATEGORY and not self.category_id:
            raise ValidationError("Ce rôle demande une catégorie.")
        if self.valid_from and self.valid_to and self.valid_to < self.valid_from:
            raise ValidationError({"valid_to": "La date de fin est avant la date de début."})

    def save(self, *args, **kwargs):
        self.clean()  # les règles de périmètre s'appliquent toujours, pas seulement dans l'admin
        super().save(*args, **kwargs)

    def end(self, on=None) -> None:
        """Retire le rôle (démission, fin de mission) sans effacer l'historique."""
        self.valid_to = on or timezone.localdate()
        self.save(update_fields=["valid_to", "updated_at"])


class AssignmentOverride(models.Model):
    """Droit ajouté ou retiré pour UNE personne, sans changer le rôle (interrupteurs)."""

    assignment = models.ForeignKey(Assignment, on_delete=models.CASCADE, related_name="overrides")
    permission = models.ForeignKey(Permission, on_delete=models.CASCADE)
    granted = models.BooleanField("accordé", help_text="Coché = ajouté, décoché = retiré.")

    class Meta:
        verbose_name = "exception de droit"
        verbose_name_plural = "exceptions de droits"
        constraints = [
            models.UniqueConstraint(
                fields=["assignment", "permission"], name="unique_assignment_override"
            ),
        ]

    def __str__(self) -> str:
        sign = "+" if self.granted else "−"
        return f"{sign} {self.permission.code}"
