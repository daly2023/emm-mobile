"""Fichier envoyé (photo, document). Le fichier lui-même est sur Cloudflare R2 (§11) :
ici on garde seulement sa description. L'envoi vers R2 arrive avec l'API."""

from django.conf import settings
from django.db import models

from apps.common.models import TimeStampedModel


class MediaAsset(TimeStampedModel):
    class Bucket(models.TextChoices):
        PUBLIC = "public", "Public (actualités, store…)"
        PRIVATE = "private", "Privé (photos de mineurs, chat, documents)"

    class Status(models.TextChoices):
        PENDING = "pending", "En cours d'envoi"
        READY = "ready", "Prêt"
        FAILED = "failed", "Échec"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="media_assets",
        verbose_name="envoyé par",
    )
    bucket = models.CharField("espace", max_length=10, choices=Bucket.choices)
    key = models.CharField("chemin du fichier", max_length=500, unique=True)
    mime = models.CharField("type", max_length=100)
    size = models.PositiveBigIntegerField("taille (octets)", null=True, blank=True)
    width = models.PositiveIntegerField("largeur", null=True, blank=True)
    height = models.PositiveIntegerField("hauteur", null=True, blank=True)
    variants = models.JSONField("versions (miniatures)", default=dict, blank=True)
    status = models.CharField(
        "statut", max_length=10, choices=Status.choices, default=Status.PENDING
    )

    class Meta:
        verbose_name = "fichier"
        verbose_name_plural = "fichiers"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return self.key
