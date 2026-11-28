"""Vrais prénoms et noms uniquement (§6.1)."""

import pytest
from django.core.exceptions import ValidationError

from apps.accounts.validators.names import normalize_name


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("ahmed", "Ahmed"),
        ("  BEN   ALI ", "Ben Ali"),
        ("ben-ali", "Ben-Ali"),
        ("o’neil", "O'Neil"),
        ("أحمد", "أحمد"),
        ("بن علي", "بن علي"),
        ("Hédi", "Hédi"),
    ],
)
def test_accepted_names_are_formatted(raw, expected):
    assert normalize_name(raw) == expected


@pytest.mark.parametrize("raw", ["Makarem1928", "Ahmed 😀", "a", "", "   ", "@hmed", "x_y"])
def test_fake_names_are_refused(raw):
    with pytest.raises(ValidationError):
        normalize_name(raw)
