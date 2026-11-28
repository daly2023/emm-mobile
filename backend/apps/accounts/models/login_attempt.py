"""Historique des tentatives de connexion (blocage après plusieurs échecs)."""

from django.db import models


class LoginAttempt(models.Model):
    identifier = models.CharField("identifiant tapé", max_length=255, db_index=True)
    ip = models.GenericIPAddressField(null=True, blank=True)
    success = models.BooleanField("réussie")
    at = models.DateTimeField("le", auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = "tentative de connexion"
        verbose_name_plural = "tentatives de connexion"
        ordering = ["-at"]

    def __str__(self) -> str:
        return f"{self.identifier} · {'ok' if self.success else 'échec'}"
