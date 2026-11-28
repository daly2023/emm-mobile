"""Nettoyage commun de l'e-mail et du téléphone (inscription et modification)."""

from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from ..validators.contact import normalize_email, normalize_phone


class NormalizedContactMixin:
    """Nettoie e-mail et téléphone AVANT le contrôle d'unicité :
    « 22 123 456 » et « +216 22 123 456 » sont reconnus comme le même numéro.

    Un champ absent de la requête n'est pas touché (important pour une modification) ;
    un champ envoyé vide devient « pas d'e-mail / pas de téléphone ».
    """

    contact_fields = (("email", normalize_email), ("phone", normalize_phone))

    def to_internal_value(self, data):
        data = data.copy() if hasattr(data, "copy") else dict(data)
        for field, normalize in self.contact_fields:
            if field not in data:
                continue
            if data[field] in ("", None):
                data[field] = None
                continue
            try:
                data[field] = normalize(data[field])
            except DjangoValidationError as exc:
                raise serializers.ValidationError({field: exc.messages}) from exc
        return super().to_internal_value(data)
