"""L'inscription d'un joueur pour une saison (§4.4 et §4.17).

- Une seule ligne par joueur et par saison : donc UNE seule catégorie par saison.
- Les lignes d'une saison clôturée ne se modifient plus.
- Un joueur qui part garde son compte et son historique ; il n'a simplement pas
  de ligne pour la saison suivante.
"""

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from apps.common.models import TimeStampedModel


class PlayerSeason(TimeStampedModel):
    class Status(models.TextChoices):
        REGISTERED = "registered", "Inscrit"
        EXIT_PENDING = "exit_pending", "Départ à confirmer"
        LEFT = "left", "Parti"

    player = models.ForeignKey(
        "members.Player", on_delete=models.CASCADE, related_name="seasons", verbose_name="joueur"
    )
    season = models.ForeignKey(
        "club.Season",
        on_delete=models.PROTECT,
        related_name="player_seasons",
        verbose_name="saison",
    )
    category = models.ForeignKey(
        "club.Category",
        on_delete=models.PROTECT,
        related_name="player_seasons",
        verbose_name="catégorie",
    )
    status = models.CharField(
        "statut", max_length=15, choices=Status.choices, default=Status.REGISTERED
    )
    licence_number = models.CharField("numéro de licence", max_length=30, blank=True)
    medical_certificate_until = models.DateField(
        "certificat médical valable jusqu'au", null=True, blank=True
    )
    joined_at = models.DateField("inscrit le")
    left_at = models.DateField("parti le", null=True, blank=True)
    left_reason = models.CharField("motif du départ", max_length=255, blank=True)
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
        verbose_name="validé par",
    )

    class Meta:
        verbose_name = "inscription de saison"
        verbose_name_plural = "inscriptions de saison"
        ordering = ["-season__start_date", "category__order"]
        constraints = [
            models.UniqueConstraint(fields=["player", "season"], name="one_category_per_season"),
        ]

    def __str__(self) -> str:
        return f"{self.player} · {self.season} · {self.category.code}"

    def clean(self) -> None:
        super().clean()
        if (
            self.category_id
            and self.player_id
            and self.category.section_id != self.player.section_id
        ):
            raise ValidationError(
                {"category": "Cette catégorie n'est pas dans la section du joueur."}
            )
        if self.season_id and self.season.is_read_only:
            raise ValidationError("Cette saison est clôturée : elle est en lecture seule.")

    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)
