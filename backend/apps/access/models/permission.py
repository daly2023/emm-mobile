"""Une action précise que le code vérifie. L'admin ne peut pas en inventer (§5.8)."""

from django.db import models

from apps.common.models import TimeStampedModel

from .feature import Feature


class Permission(TimeStampedModel):
    class Level(models.TextChoices):
        NORMAL = "normal", "Normale"
        SENSITIVE = "sensitive", "Sensible (confirmation + journal)"
        PROTECTED = "protected", "Protégée (directeur uniquement)"

    code = models.CharField(max_length=60, unique=True)
    feature = models.ForeignKey(
        Feature,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="permissions",
        verbose_name="fonctionnalité",
    )
    name_fr = models.CharField("nom (fr)", max_length=150)
    name_ar = models.CharField("nom (darija)", max_length=150, blank=True)
    description_fr = models.TextField("description (fr)", blank=True)
    description_ar = models.TextField("description (darija)", blank=True)
    level = models.CharField("niveau", max_length=10, choices=Level.choices, default=Level.NORMAL)

    class Meta:
        verbose_name = "permission"
        verbose_name_plural = "permissions"
        ordering = ["code"]

    def __str__(self) -> str:
        return f"{self.code} · {self.name_fr}"
