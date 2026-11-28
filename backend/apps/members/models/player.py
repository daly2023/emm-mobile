"""Le joueur : son identité au club, permanente d'une saison à l'autre.

- ID joueur définitif `EMM-{SECTION}-{NUMÉRO}` (ex. EMM-FB-0217), sans la catégorie.
- Un enfant sans téléphone n'a pas de compte (`user` vide) : son parent le gère.
- La catégorie n'est pas ici : elle change chaque saison (voir PlayerSeason).
"""

from django.conf import settings
from django.db import models, transaction

from apps.common.models import TimeStampedModel


class PlayerIdCounter(models.Model):
    """Dernier numéro attribué par section. Verrouillé pendant l'attribution :
    deux joueurs acceptés en même temps ne reçoivent jamais le même numéro."""

    section = models.OneToOneField("club.Section", on_delete=models.PROTECT, primary_key=True)
    last_number = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = "compteur d'ID joueur"
        verbose_name_plural = "compteurs d'ID joueur"

    def __str__(self) -> str:
        return f"{self.section.code} : {self.last_number}"

    @classmethod
    def next_player_id(cls, section) -> str:
        with transaction.atomic():
            cls.objects.get_or_create(section=section)
            counter = cls.objects.select_for_update().get(section=section)
            counter.last_number += 1
            counter.save(update_fields=["last_number"])
        return f"EMM-{section.code}-{counter.last_number:04d}"


class Player(TimeStampedModel):
    class Status(models.TextChoices):
        ACTIVE = "active", "Actif"
        INACTIVE = "inactive", "Inactif"

    player_id = models.CharField("ID joueur", max_length=20, unique=True, editable=False)
    first_name = models.CharField("prénom", max_length=60)
    last_name = models.CharField("nom", max_length=60)
    birth_date = models.DateField("date de naissance")
    section = models.ForeignKey("club.Section", on_delete=models.PROTECT, related_name="players")
    photo = models.ForeignKey(
        "media.MediaAsset", on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="player",
        verbose_name="compte",
        help_text="Vide pour un enfant géré par son parent.",
    )
    member_code = models.CharField("ID membre", max_length=10, unique=True)
    position = models.CharField("poste", max_length=30, blank=True)
    status = models.CharField(
        "statut", max_length=10, choices=Status.choices, default=Status.ACTIVE
    )

    class Meta:
        verbose_name = "joueur"
        verbose_name_plural = "joueurs"
        ordering = ["last_name", "first_name"]

    def __str__(self) -> str:
        return f"{self.first_name} {self.last_name} ({self.player_id})"

    def save(self, *args, **kwargs):
        if not self.player_id:
            self.player_id = PlayerIdCounter.next_player_id(self.section)
        super().save(*args, **kwargs)
