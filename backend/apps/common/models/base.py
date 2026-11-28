"""Conventions communes à tous les modèles (§4).

- Clé primaire UUID : les identifiants exposés par l'API ne se devinent pas.
- created_at / updated_at sur chaque ligne.
- Les montants sont stockés en millimes (entiers) : 10 DT = 10000.
"""

import uuid

from django.db import models


class TimeStampedModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField("créé le", auto_now_add=True)
    updated_at = models.DateTimeField("modifié le", auto_now=True)

    class Meta:
        abstract = True
