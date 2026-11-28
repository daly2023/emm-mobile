"""Nettoyage de l'e-mail et du téléphone, tous deux facultatifs (§6.1)."""

import re

from django.core.exceptions import ValidationError

_PHONE_PATTERN = re.compile(r"^\+\d{8,15}$")


def normalize_email(value: str | None) -> str | None:
    if value is None:
        return None
    value = value.strip().lower()
    return value or None


def normalize_phone(value: str | None) -> str | None:
    """« 22 123 456 » → « +21622123456 ». Vide → None."""
    if value is None:
        return None
    digits = re.sub(r"[\s.\-()]", "", value)
    if not digits:
        return None
    if digits.startswith("00"):
        digits = "+" + digits[2:]
    elif re.fullmatch(r"\d{8}", digits):
        digits = "+216" + digits  # numéro tunisien à 8 chiffres
    if not _PHONE_PATTERN.match(digits):
        raise ValidationError("Numéro de téléphone invalide.", code="invalid_phone")
    return digits
