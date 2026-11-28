"""Données de départ communes à tous les tests."""

from datetime import date

import pytest

from apps.club.models import Category, Season, Section


@pytest.fixture
def season(db):
    return Season.objects.create(
        name="2026-27",
        start_date=date(2026, 7, 1),
        end_date=date(2027, 6, 30),
        status=Season.Status.CURRENT,
    )


@pytest.fixture
def football(db):
    return Section.objects.create(code="FB", name_fr="Football", order=1)


@pytest.fixture
def handball(db):
    return Section.objects.create(code="HB", name_fr="Handball", order=2)


@pytest.fixture
def u11(football):
    return Category.objects.create(
        section=football, code="U11", name_fr="École", order=1, age_min=6, age_max=11
    )


@pytest.fixture
def u13(football):
    return Category.objects.create(
        section=football, code="U13", name_fr="Minimes", order=2, age_min=12, age_max=13
    )


@pytest.fixture
def u15(football):
    return Category.objects.create(
        section=football, code="U15", name_fr="Cadets", order=3, age_min=14, age_max=15
    )


@pytest.fixture
def make_user(db):
    from apps.accounts.models import User

    def _make(first_name="Ahmed", last_name="Ben Ali", **extra):
        return User.objects.create_user(
            first_name=first_name, last_name=last_name, password="Mahdia-2026!", **extra
        )

    return _make
