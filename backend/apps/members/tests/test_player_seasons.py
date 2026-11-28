"""Une seule catégorie par saison, et les saisons clôturées en lecture seule (§4.17)."""

from datetime import date

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError

from apps.club.models import Category, Season
from apps.members.models import Player, PlayerSeason


@pytest.fixture
def player(football):
    return Player.objects.create(
        first_name="Ahmed",
        last_name="Ben Ali",
        birth_date=date(2014, 4, 2),
        section=football,
        member_code="M-123456",
    )


def register(player, season, category):
    return PlayerSeason.objects.create(
        player=player, season=season, category=category, joined_at=date(2026, 8, 1)
    )


def test_one_category_per_season(player, season, u13, u15):
    register(player, season, u13)
    with pytest.raises(IntegrityError):
        register(player, season, u15)


def test_new_season_gives_a_new_registration_and_keeps_the_old_one(player, season, u13, u15):
    register(player, season, u13)
    season.status = Season.Status.CLOSED
    season.save()
    next_season = Season.objects.create(
        name="2027-28",
        start_date=date(2027, 7, 1),
        end_date=date(2028, 6, 30),
        status=Season.Status.CURRENT,
    )
    register(player, next_season, u15)
    assert list(player.seasons.values_list("category__code", flat=True)) == ["U15", "U13"]


def test_closed_season_is_read_only(player, season, u13):
    registration = register(player, season, u13)
    season.status = Season.Status.CLOSED
    season.save()
    registration.licence_number = "123"
    with pytest.raises(ValidationError):
        registration.save()


def test_category_must_be_in_player_section(player, season, handball):
    hb = Category.objects.create(
        section=handball, code="U13", name_fr="Minimes", order=2, age_min=12, age_max=13
    )
    with pytest.raises(ValidationError):
        register(player, season, hb)
