"""Catégorie d'âge d'une section (École, Minimes, Cadets…).

- `order` dit quelle catégorie est plus âgée (plus grand = plus âgé).
- `age_min` / `age_max` servent à PROPOSER la catégorie d'un joueur à chaque saison.
  Âge retenu = année de fin de la saison − année de naissance
  (règle à confirmer avec le club, §14 point 12).
"""

from django.db import models
from django.db.models import F, Q

from apps.common.models import TimeStampedModel

from .section import Section


class Category(TimeStampedModel):
    section = models.ForeignKey(Section, on_delete=models.PROTECT, related_name="categories")
    code = models.CharField(max_length=10, help_text="Ex. U13")
    name_fr = models.CharField("nom (fr)", max_length=50, help_text="Ex. Minimes")
    name_ar = models.CharField("nom (darija)", max_length=50, blank=True)
    order = models.PositiveSmallIntegerField("ordre (du plus jeune au plus âgé)")
    age_min = models.PositiveSmallIntegerField("âge minimum")
    age_max = models.PositiveSmallIntegerField("âge maximum")
    is_active = models.BooleanField("active", default=True)

    class Meta:
        verbose_name = "catégorie"
        verbose_name_plural = "catégories"
        ordering = ["section__order", "order"]
        constraints = [
            models.UniqueConstraint(fields=["section", "code"], name="unique_category_code"),
            models.UniqueConstraint(fields=["section", "order"], name="unique_category_order"),
            models.CheckConstraint(
                condition=Q(age_max__gte=F("age_min")), name="category_age_range"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.name_fr} {self.code} ({self.section.code})"

    def is_older_than(self, other: "Category") -> bool:
        return self.section_id == other.section_id and self.order > other.order

    @staticmethod
    def age_in_season(birth_date, season) -> int:
        return season.end_date.year - birth_date.year

    @classmethod
    def suggest(cls, section, birth_date, season) -> "Category | None":
        """Catégorie proposée pour un joueur, selon son âge dans la saison."""
        age = cls.age_in_season(birth_date, season)
        return (
            cls.objects.filter(section=section, is_active=True, age_min__lte=age, age_max__gte=age)
            .order_by("order")
            .first()
        )
