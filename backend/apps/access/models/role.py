"""Rôles (système ou créés par l'admin), leurs droits par défaut et leur historique."""

from django.conf import settings
from django.db import models

from apps.common.models import TimeStampedModel

from .permission import Permission


class Role(TimeStampedModel):
    class ScopeType(models.TextChoices):
        CLUB = "club", "Club entier"
        SECTION = "section", "Par section"
        CATEGORY = "category", "Par catégorie"

    code = models.CharField(max_length=40, unique=True)
    name_fr = models.CharField("nom (fr)", max_length=100)
    name_ar = models.CharField("nom (darija)", max_length=100, blank=True)
    description = models.TextField(blank=True)
    color = models.CharField("couleur", max_length=7, blank=True)
    icon = models.CharField("icône", max_length=40, blank=True)
    is_system = models.BooleanField(
        "rôle système", default=False, help_text="Livré avec l'app, ne peut pas être supprimé."
    )
    scope_type = models.CharField("portée", max_length=10, choices=ScopeType.choices)
    is_active = models.BooleanField("actif", default=True)
    permissions = models.ManyToManyField(
        Permission, through="RolePermission", related_name="roles", blank=True
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
        verbose_name="créé par",
    )

    class Meta:
        verbose_name = "rôle"
        verbose_name_plural = "rôles"
        ordering = ["name_fr"]

    def __str__(self) -> str:
        return self.name_fr


class RolePermission(models.Model):
    """Droits par défaut d'un rôle."""

    role = models.ForeignKey(Role, on_delete=models.CASCADE)
    permission = models.ForeignKey(Permission, on_delete=models.CASCADE)

    class Meta:
        verbose_name = "droit du rôle"
        verbose_name_plural = "droits du rôle"
        constraints = [
            models.UniqueConstraint(fields=["role", "permission"], name="unique_role_permission"),
        ]

    def __str__(self) -> str:
        return f"{self.role} → {self.permission.code}"


class RoleChangeLog(models.Model):
    """Historique de chaque modification de rôle (§5.8)."""

    role = models.ForeignKey(Role, on_delete=models.CASCADE, related_name="change_logs")
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+"
    )
    before = models.JSONField("avant", default=dict)
    after = models.JSONField("après", default=dict)
    at = models.DateTimeField("le", auto_now_add=True)

    class Meta:
        verbose_name = "historique de rôle"
        verbose_name_plural = "historique des rôles"
        ordering = ["-at"]

    def __str__(self) -> str:
        return f"{self.role} · {self.at:%d/%m/%Y %H:%M}"
