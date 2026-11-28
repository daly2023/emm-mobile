"""GET /api/v1/me/capabilities/ : ce que l'app affiche selon le rôle (§5.6)."""

from datetime import date

import pytest
from rest_framework.test import APIClient

from apps.access.models import Assignment, AssignmentOverride, Feature, Permission, Role
from apps.access.services import sync_access_catalog
from apps.accounts.services.tokens import open_session
from apps.members.models import ParentLink, Player, PlayerSeason


@pytest.fixture
def catalog(db):
    sync_access_catalog()


def client_for(user) -> APIClient:
    api = APIClient()
    session = open_session(user, platform="web")
    api.credentials(HTTP_AUTHORIZATION=f"Bearer {session['access']}")
    return api


def caps(user) -> dict:
    response = client_for(user).get("/api/v1/me/capabilities/")
    assert response.status_code == 200
    return response.json()


def test_requires_login(db):
    assert APIClient().get("/api/v1/me/capabilities/").status_code == 401


def test_simple_supporter(make_user, catalog):
    data = caps(make_user())
    assert data["roles"] == []
    assert data["permissions"] == {}
    assert data["is_player"] is False and data["player"] is None
    assert data["children"] == []
    assert "chat" in data["features"]


def test_coach_gets_role_and_scoped_permissions(make_user, catalog, season, u13):
    coach = make_user("Karim", "Trabelsi")
    Assignment.objects.create(
        user=coach, role=Role.objects.get(code="coach"), category=u13, season=season
    )
    data = caps(coach)
    assert data["roles"] == [
        {"role": "coach", "name": "Coach", "section": "FB", "category": "U13", "season": "2026-27"}
    ]
    assert data["permissions"]["attendance.mark"] == [{"section": "FB", "category": "U13"}]
    assert "finance.view" not in data["permissions"]


def test_overrides_and_disabled_features_are_applied(make_user, catalog, season, u13):
    coach = make_user("Karim", "Trabelsi")
    assignment = Assignment.objects.create(
        user=coach, role=Role.objects.get(code="coach"), category=u13, season=season
    )
    AssignmentOverride.objects.create(
        assignment=assignment,
        permission=Permission.objects.get(code="attendance.mark"),
        granted=False,
    )
    Feature.objects.filter(code="chat").update(enabled=False)
    data = caps(coach)
    assert "attendance.mark" not in data["permissions"]
    assert "chat.manage_group" not in data["permissions"]  # module éteint
    assert "chat" not in data["features"]


def test_ended_role_disappears(make_user, catalog, season, u13):
    coach = make_user("Karim", "Trabelsi")
    assignment = Assignment.objects.create(
        user=coach, role=Role.objects.get(code="coach"), category=u13, season=season
    )
    assignment.end(on=date(2020, 1, 1))
    assert caps(coach)["roles"] == []


def test_player_and_parent_status(make_user, catalog, season, football, u13, u11):
    user = make_user()
    player = Player.objects.create(
        first_name="Ahmed",
        last_name="Ben Ali",
        birth_date=date(2014, 3, 1),
        section=football,
        user=user,
        member_code=user.member_code,
    )
    PlayerSeason.objects.create(
        player=player, season=season, category=u13, joined_at=date(2026, 8, 1)
    )
    child = Player.objects.create(
        first_name="Amine",
        last_name="Ben Ali",
        birth_date=date(2018, 1, 1),
        section=football,
        member_code="M-555555",
    )
    ParentLink.objects.create(parent=user, player=child, relation="pere", status="approved")

    data = caps(user)
    assert data["is_player"] is True
    assert data["player"]["category"] == "U13" and data["player"]["season"] == "2026-27"
    assert data["children"] == [child.player_id]
