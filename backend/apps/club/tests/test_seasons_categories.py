"""Saisons et catégories (§4.3 et §4.17)."""

from datetime import date

import pytest
from django.db import IntegrityError

from apps.club.models import Category, Season


def test_only_one_current_season(season):
    with pytest.raises(IntegrityError):
        Season.objects.create(
            name="2027-28",
            start_date=date(2027, 7, 1),
            end_date=date(2028, 6, 30),
            status=Season.Status.CURRENT,
        )


def test_next_season_can_be_prepared_while_current_runs(season):
    Season.objects.create(name="2027-28", start_date=date(2027, 7, 1), end_date=date(2028, 6, 30))
    assert Season.get_current() == season


def test_season_must_end_after_it_starts(db):
    with pytest.raises(IntegrityError):
        Season.objects.create(name="X", start_date=date(2027, 7, 1), end_date=date(2027, 1, 1))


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
