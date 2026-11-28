"""Vrais prénoms et noms (§6.1).

- Uniquement des lettres (latines ou arabes), espaces, tirets et apostrophes.
- Au moins 2 lettres.
- Mise en forme automatique : « ahmed BEN ALI » → « Ahmed Ben Ali ».
"""

import re
import unicodedata

from django.core.exceptions import ValidationError

_ALLOWED_PUNCTUATION = {" ", "-", "'"}
_MIN_LETTERS = 2
_MAX_LENGTH = 60


def normalize_name(value: str) -> str:
    """Nettoie et met en forme un prénom ou un nom. Lève ValidationError s'il est refusé."""
    if value is None:
        raise ValidationError("Ce champ est obligatoire.", code="required")

    cleaned = unicodedata.normalize("NFC", value).replace("’", "'")
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" -'")

    if not cleaned:
        raise ValidationError("Ce champ est obligatoire.", code="required")
    if len(cleaned) > _MAX_LENGTH:
        raise ValidationError("Ce nom est trop long.", code="too_long")

    letters = 0
    for char in cleaned:
        kind = unicodedata.category(char)[0]
        if kind == "L":
            letters += 1
        elif kind == "M":
            continue  # signes diacritiques (voyelles arabes, accents combinés)
        elif char not in _ALLOWED_PUNCTUATION:
            raise ValidationError(
                "Écris ton vrai nom : lettres uniquement "
                "(pas de chiffres, d'emojis ni de symboles).",
                code="invalid_characters",
            )
    if letters < _MIN_LETTERS:
        raise ValidationError("Ce nom est trop court.", code="too_short")

    # Majuscule au début de chaque mot (sans effet sur les lettres arabes)
    return " ".join(_capitalize_word(word) for word in cleaned.split(" "))


def _capitalize_word(word: str) -> str:
    # « ben-ali » → « Ben-Ali », « o'neil » → « O'Neil »
    parts = re.split(r"([-'])", word.lower())
    return "".join(p if p in ("-", "'") else p[:1].upper() + p[1:] for p in parts)
