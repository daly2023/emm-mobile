"""Données communes aux tests des groupes : un coach U13 Football et son groupe."""

from datetime import date

import pytest

from apps.access.models import Assignment, Role
from apps.access.services import sync_access_catalog
from apps.members.models import Player, PlayerRequest, PlayerSeason
from apps.messaging.services.groups import create_group


@pytest.fixture
def catalog(db):
    sync_access_catalog()


@pytest.fixture
def coach(make_user, catalog, season, u13):
    user = make_user("Karim", "Trabelsi")
    Assignment.objects.create(
        user=user, role=Role.objects.get(code="coach"), category=u13, season=season
    )
    return user


@pytest.fixture
def group(coach, u13):
    return create_group(coach, category=u13)


@pytest.fixture
def pending_request(make_user, football):
    """Un supporter qui a coché « je suis joueur » (Football)."""

    def _make(first="Ahmed", last="Ben Ali", section=None):
        user = make_user(first, last, birth_date=date(2014, 3, 1))
        return PlayerRequest.objects.create(
            requested_by=user,
            for_self=True,
            first_name=first,
            last_name=last,
            birth_date=date(2014, 3, 1),
            section=section or football,
        )

    return _make


@pytest.fixture
def registered_player(football, season):
    """Un joueur déjà inscrit dans une catégorie pour la saison."""
    counter = {"n": 100000}

    def _make(category, first="Youssef", last="Jlassi", user=None):
        counter["n"] += 1
        player = Player.objects.create(
            first_name=first,
            last_name=last,
            birth_date=date(2014, 1, 1),
            section=category.section,
            user=user,
            member_code=user.member_code if user else f"M-{counter['n']}",
        )
        PlayerSeason.objects.create(
            player=player, season=season, category=category, joined_at=date(2026, 8, 1)
        )
        return player

    return _make
