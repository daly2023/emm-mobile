"""Écran Validations de l'admin : départs à confirmer, demandes de joueur restantes."""

from datetime import date

import pytest
from rest_framework.test import APIClient

from apps.access.models import Assignment, Role
from apps.access.services import sync_access_catalog
from apps.accounts.services.tokens import open_session
from apps.members.models import Player, PlayerRequest, PlayerSeason
from apps.messaging.services import membership
from apps.messaging.services.groups import create_group


def client_for(user) -> APIClient:
    api = APIClient()
    api.credentials(HTTP_AUTHORIZATION=f"Bearer {open_session(user, platform='web')['access']}")
    return api


@pytest.fixture
def catalog(db):
    sync_access_catalog()


@pytest.fixture
def admin_api(make_user, catalog):
    admin = make_user("Leila", "Haddad")
    Assignment.objects.create(user=admin, role=Role.objects.get(code="admin"))
    return client_for(admin)


@pytest.fixture
def coach(make_user, catalog, season, u13):
    user = make_user("Karim", "Trabelsi")
    Assignment.objects.create(
        user=user, role=Role.objects.get(code="coach"), category=u13, season=season
    )
    return user


@pytest.fixture
def removed_player(coach, u13, u11, season, football):
    """Un joueur U13 retiré par son coach (départ à confirmer), aussi surclassé ailleurs."""
    group = create_group(coach, category=u13)
    player = Player.objects.create(
        first_name="Youssef",
        last_name="Jlassi",
        birth_date=date(2014, 1, 1),
        section=football,
        member_code="M-111111",
    )
    PlayerSeason.objects.create(
        player=player, season=season, category=u13, joined_at=date(2026, 8, 1)
    )
    membership.add_by_code(group, player.member_code, by=coach)
    membership.remove_player(group, player, by=coach)
    return player, group


def _pending_request(make_user, section, first="Rami", birth=date(2014, 1, 15)):
    user = make_user(first, "Mansour", birth_date=birth)
    return PlayerRequest.objects.create(
        requested_by=user,
        for_self=True,
        first_name=first,
        last_name="Mansour",
        birth_date=birth,
        section=section,
    )


# --- Départs à confirmer ------------------------------------------------------------


def test_admin_sees_the_pending_exit_with_the_coach_name(admin_api, removed_player):
    exits = admin_api.get("/api/v1/admin/player-exits/").json()
    assert len(exits) == 1
    assert exits[0]["name"] == "Youssef Jlassi" and exits[0]["category"] == "U13"
    assert exits[0]["removed_by"] == "Karim Trabelsi"


def test_confirming_the_exit_removes_him_from_the_club_for_the_season(admin_api, removed_player):
    player, _ = removed_player
    registration = PlayerSeason.objects.get(player=player)
    response = admin_api.post(
        f"/api/v1/admin/player-exits/{registration.pk}/confirm/",
        {"reason": "Déménagement"},
        format="json",
    )
    assert response.status_code == 200
    registration.refresh_from_db()
    assert (
        registration.status == PlayerSeason.Status.LEFT
        and registration.left_reason == "Déménagement"
    )
    assert admin_api.get("/api/v1/admin/player-exits/").json() == []
    assert Player.objects.filter(pk=player.pk).exists()  # l'historique reste


def test_keeping_the_player_puts_him_back_in_the_group(admin_api, removed_player):
    player, group = removed_player
    registration = PlayerSeason.objects.get(player=player)
    assert (
        admin_api.post(f"/api/v1/admin/player-exits/{registration.pk}/restore/").status_code == 200
    )
    registration.refresh_from_db()
    assert registration.status == PlayerSeason.Status.REGISTERED
    assert group.group_players.filter(player=player, left_at__isnull=True).exists()


def test_an_exit_cannot_be_handled_twice(admin_api, removed_player):
    player, _ = removed_player
    registration = PlayerSeason.objects.get(player=player)
    admin_api.post(f"/api/v1/admin/player-exits/{registration.pk}/confirm/")
    response = admin_api.post(f"/api/v1/admin/player-exits/{registration.pk}/restore/")
    assert response.status_code == 400 and response.json()["code"] == "not_pending"


def test_coach_cannot_confirm_exits(coach, removed_player):
    player, _ = removed_player
    registration = PlayerSeason.objects.get(player=player)
    api = client_for(coach)
    assert api.get("/api/v1/admin/player-exits/").json() == []
    assert api.post(f"/api/v1/admin/player-exits/{registration.pk}/confirm/").status_code == 404


# --- Demandes de joueur restantes ---------------------------------------------------


def test_admin_sees_pending_requests_with_a_suggested_category(
    admin_api, make_user, football, season, u13
):
    _pending_request(make_user, football)  # né en 2014 → 13 ans en 2027 → U13
    requests = admin_api.get("/api/v1/admin/player-requests/").json()
    assert requests[0]["name"] == "Rami Mansour"
    assert requests[0]["age"] == 13
    assert requests[0]["suggested_category"] == str(u13.pk)


def test_admin_accepts_a_request_in_a_category(admin_api, make_user, football, season, u13):
    request = _pending_request(make_user, football)
    response = admin_api.post(
        f"/api/v1/admin/player-requests/{request.pk}/accept/",
        {"category": str(u13.pk)},
        format="json",
    )
    assert response.status_code == 200
    request.refresh_from_db()
    assert request.status == "accepted" and request.decided_via == "admin"
    assert PlayerSeason.objects.get(player=request.player).category == u13


def test_admin_rejects_a_request_with_a_reason(admin_api, make_user, football, season):
    request = _pending_request(make_user, football)
    admin_api.post(
        f"/api/v1/admin/player-requests/{request.pk}/reject/",
        {"reason": "Inconnu du coach"},
        format="json",
    )
    request.refresh_from_db()
    assert request.status == "rejected" and request.reject_reason == "Inconnu du coach"


def test_section_manager_only_sees_his_section(make_user, catalog, football, handball, season):
    manager = make_user("Responsable", "Foot")
    Assignment.objects.create(
        user=manager, role=Role.objects.get(code="responsable"), section=football
    )
    _pending_request(make_user, football, "Ali")
    hb = _pending_request(make_user, handball, "Hand")
    api = client_for(manager)
    assert [r["name"] for r in api.get("/api/v1/admin/player-requests/").json()] == ["Ali Mansour"]
    assert api.post(f"/api/v1/admin/player-requests/{hb.pk}/reject/").status_code == 404


def test_categories_of_a_section(admin_api, u11, u13, handball):
    codes = [c["code"] for c in admin_api.get("/api/v1/club/categories/", {"section": "FB"}).json()]
    assert codes == ["U11", "U13"]
