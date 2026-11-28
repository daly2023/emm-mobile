"""Saisons et catégories (§4.3 et §4.17)."""

from datetime import date

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError

from apps.club.models import Category, Season


def new_season(name, start, end, status=Season.Status.PREPARING):
    return Season.objects.create(name=name, start_date=start, end_date=end, status=status)


def test_only_one_current_season(season):
    with pytest.raises(ValidationError, match="déjà une saison en cours"):
        new_season("2027-28", date(2027, 7, 1), date(2028, 6, 30), Season.Status.CURRENT)


def test_database_also_refuses_two_current_seasons(season):
    # Même si quelqu'un contournait les contrôles, la base refuse elle-même.
    other = Season(
        name="2027-28",
        start_date=date(2027, 7, 1),
        end_date=date(2028, 6, 30),
        status=Season.Status.CURRENT,
    )
    with pytest.raises(IntegrityError):
        super(Season, other).save()


def test_next_season_can_be_prepared_while_current_runs(season):
    new_season("2027-28", date(2027, 7, 1), date(2028, 6, 30))
    assert Season.get_current() == season


def test_only_one_season_in_preparation(season):
    new_season("2027-28", date(2027, 7, 1), date(2028, 6, 30))
    with pytest.raises(ValidationError, match="déjà une saison en préparation"):
        new_season("2028-29", date(2028, 7, 1), date(2029, 6, 30))


def test_new_season_cannot_be_created_closed(season):
    with pytest.raises(ValidationError, match="Clôturée"):
        new_season("2025-26", date(2025, 7, 1), date(2026, 6, 30), Season.Status.CLOSED)


def test_existing_season_can_be_closed(season):
    season.status = Season.Status.CLOSED
    season.save()
    assert Season.get_current() is None


def test_seasons_cannot_overlap(season):
    with pytest.raises(ValidationError, match="chevauchent la saison 2026-27"):
        new_season("2027-28", date(2027, 3, 1), date(2028, 2, 28))


def test_season_must_end_after_it_starts(db):
    with pytest.raises(ValidationError, match="après le début"):
        new_season("X", date(2027, 7, 1), date(2027, 1, 1))


def test_category_is_suggested_from_birth_year(season, football, u11, u13, u15):
    assert Category.suggest(football, date(2014, 3, 10), season) == u13  # 13 ans en 2027
    assert Category.suggest(football, date(2015, 11, 2), season) == u13  # 12 ans
    assert Category.suggest(football, date(2013, 1, 1), season) == u15  # 14 ans
    assert Category.suggest(football, date(2018, 5, 5), season) == u11  # 9 ans


def test_no_suggestion_outside_age_ranges(season, football, u13):
    assert Category.suggest(football, date(1990, 1, 1), season) is None


def test_older_category(u11, u13, u15, handball):
    hb_u13 = Category.objects.create(
        section=handball, code="U13", name_fr="Minimes", order=2, age_min=12, age_max=13
    )
    assert u15.is_older_than(u13)
    assert not u11.is_older_than(u13)
    assert not hb_u13.is_older_than(u11)  # pas la même section
