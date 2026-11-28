"""Identifiant de connexion généré automatiquement et ID membre (§6.1).

- Identifiant de connexion : « ahmed.benali », puis « ahmed.benali2 »… s'il est pris.
- ID membre : « M-482137 », 6 chiffres tirés au hasard, à donner au coach.
"""

import re
import secrets

from django.apps import apps
from unidecode import unidecode

# Translittération simple de l'arabe vers des lettres latines, à la tunisienne.
# Elle est approximative (les voyelles courtes ne s'écrivent pas en arabe) :
# « أحمد بن علي » → « ahmd.bnali ». L'identifiant reste affiché dans le profil.
_ARABIC_TO_LATIN = {
    "ا": "a",
    "أ": "a",
    "إ": "i",
    "آ": "a",
    "ء": "",
    "ؤ": "o",
    "ئ": "i",
    "ب": "b",
    "ت": "t",
    "ث": "th",
    "ج": "j",
    "ح": "h",
    "خ": "kh",
    "د": "d",
    "ذ": "dh",
    "ر": "r",
    "ز": "z",
    "س": "s",
    "ش": "ch",
    "ص": "s",
    "ض": "d",
    "ط": "t",
    "ظ": "dh",
    "ع": "a",
    "غ": "gh",
    "ف": "f",
    "ق": "k",
    "ك": "k",
    "ل": "l",
    "م": "m",
    "ن": "n",
    "ه": "h",
    "ة": "a",
    "و": "ou",
    "ي": "i",
    "ى": "a",
    "ڤ": "v",
    "پ": "p",
}

_USERNAME_PART_MAX = 20
_FALLBACK = "membre"

MEMBER_CODE_PREFIX = "M-"
MEMBER_CODE_PATTERN = re.compile(r"^M-[1-9]\d{5}$")


def to_latin_slug(value: str) -> str:
    """Transforme un prénom ou un nom en lettres latines minuscules, sans espace."""
    transliterated = "".join(_ARABIC_TO_LATIN.get(char, char) for char in value)
    ascii_text = unidecode(transliterated).lower()
    return re.sub(r"[^a-z]", "", ascii_text)[:_USERNAME_PART_MAX]


def username_base(first_name: str, last_name: str) -> str:
    first = to_latin_slug(first_name)
    last = to_latin_slug(last_name)
    if first and last:
        return f"{first}.{last}"
    return first or last or _FALLBACK


def generate_username(first_name: str, last_name: str) -> str:
    """Premier identifiant libre : base, base2, base3…"""
    user_model = apps.get_model("accounts", "User")
    base = username_base(first_name, last_name)
    taken = set(
        user_model.objects.filter(username__startswith=base).values_list("username", flat=True)
    )
    if base not in taken:
        return base
    number = 2
    while f"{base}{number}" in taken:
        number += 1
    return f"{base}{number}"


# Endroits où un ID membre peut déjà être utilisé (compte, profil enfant, demande en cours)
_MEMBER_CODE_FIELDS = [
    ("accounts", "User", "member_code"),
    ("members", "Player", "member_code"),
    ("members", "PlayerRequest", "code"),
]


def _member_code_in_use(code: str) -> bool:
    for app_label, model_name, field in _MEMBER_CODE_FIELDS:
        try:
            model = apps.get_model(app_label, model_name)
        except LookupError:
            continue
        if model.objects.filter(**{field: code}).exists():
            return True
    return False


def generate_member_code() -> str:
    """ID membre unique, impossible à deviner à partir d'un autre (tiré au hasard)."""
    while True:
        code = f"{MEMBER_CODE_PREFIX}{secrets.randbelow(900_000) + 100_000}"
        if not _member_code_in_use(code):
            return code
