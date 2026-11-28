"""API des groupes : ce que voit et peut faire chacun (coach, joueur, inconnu)."""

from datetime import date

import pytest
from rest_framework.test import APIClient

from apps.accounts.services.tokens import open_session
from apps.messaging.models import GroupInvitation


def client_for(user) -> APIClient:
    api = APIClient()
    api.credentials(HTTP_AUTHORIZATION=f"Bearer {open_session(user, platform='web')['access']}")
    return api


@pytest.fixture
def coach_api(coach):
    return client_for(coach)


def test_coach_sees_his_categories_and_creates_a_group(coach_api, u13):
    categories = coach_api.get("/api/v1/groups/categories/").json()
    assert [c["code"] for c in categories] == ["U13"]

    response = coach_api.post("/api/v1/groups/", {"category": str(u13.pk)}, format="json")
    assert response.status_code == 201
    body = response.json()
    assert body["title"] == "Minimes U13 · 2026-27"
    assert body["can_manage"] is True and body["players_count"] == 0


def test_coach_cannot_create_a_group_in_another_category(coach_api, u15):
    response = coach_api.post("/api/v1/groups/", {"category": str(u15.pk)}, format="json")
    assert response.status_code == 403


def test_lookup_then_add_a_pending_request(coach_api, group, pending_request):
    request = pending_request()
    preview = coach_api.get(f"/api/v1/groups/{group.pk}/lookup/", {"code": request.code}).json()
    assert preview["outcome"] == "register" and preview["allowed"] is True
    assert preview["name"] == "Ahmed Ben Ali"

    added = coach_api.post(
        f"/api/v1/groups/{group.pk}/members/", {"code": request.code}, format="json"
    )
    assert added.status_code == 200
    assert added.json()["player_id"] == "EMM-FB-0001"

    detail = coach_api.get(f"/api/v1/groups/{group.pk}/").json()
    assert [p["player_id"] for p in detail["players"]] == ["EMM-FB-0001"]
    assert detail["players"][0]["category"] == "U13"


def test_refused_addition_returns_a_clear_error(coach_api, group, registered_player, u15):
    player = registered_player(u15)
    response = coach_api.post(
        f"/api/v1/groups/{group.pk}/members/", {"code": player.member_code}, format="json"
    )
    assert response.status_code == 400
    assert response.json()["code"] == "refused_older"


def test_whole_category_and_remove(coach_api, group, registered_player, u13):
    player = registered_player(u13)
    assert coach_api.post(f"/api/v1/groups/{group.pk}/members/whole-category/").json() == {
        "added": 1
    }
    response = coach_api.post(f"/api/v1/groups/{group.pk}/players/{player.player_id}/remove/")
    assert response.json()["result"] == "exit_pending"


def test_player_sees_his_group_but_cannot_manage_it(
    coach_api, group, registered_player, make_user, u13
):
    user = make_user("Youssef", "Jlassi")
    player = registered_player(u13, user=user)
    coach_api.post(
        f"/api/v1/groups/{group.pk}/members/", {"code": player.member_code}, format="json"
    )

    api = client_for(user)
    groups = api.get("/api/v1/groups/").json()
    assert len(groups) == 1
    assert groups[0]["can_manage"] is False and groups[0]["my_role"] == "player"
    assert api.get(f"/api/v1/groups/{group.pk}/").status_code == 200
    assert api.get(f"/api/v1/groups/{group.pk}/lookup/", {"code": "M-1"}).status_code == 404
    assert api.post(f"/api/v1/groups/{group.pk}/members/whole-category/").status_code == 404


def test_stranger_cannot_see_the_group(group, make_user):
    api = client_for(make_user("Simple", "Supporter"))
    assert api.get("/api/v1/groups/").json() == []
    assert api.get(f"/api/v1/groups/{group.pk}/").status_code == 404


def test_supporter_accepts_the_coach_proposal(coach_api, group, make_user):
    supporter = make_user("Sami", "Sansdemande", birth_date=date(2014, 5, 5))
    coach_api.post(
        f"/api/v1/groups/{group.pk}/members/", {"code": supporter.member_code}, format="json"
    )
    detail = coach_api.get(f"/api/v1/groups/{group.pk}/").json()
    assert detail["pending_invitations"][0]["name"] == "Sami Sansdemande"

    api = client_for(supporter)
    invitations = api.get("/api/v1/me/group-invitations/").json()
    assert invitations[0]["group"] == "Minimes U13 · 2026-27"
    assert invitations[0]["invited_by"] == "Karim Trabelsi"

    accepted = api.post(f"/api/v1/group-invitations/{invitations[0]['id']}/accept/")
    assert accepted.status_code == 200
    assert accepted.json()["player_id"].startswith("EMM-FB-")
    assert api.get("/api/v1/me/capabilities/").json()["is_player"] is True


def test_supporter_declines_the_coach_proposal(coach_api, group, make_user):
    supporter = make_user("Sami", "Sansdemande", birth_date=date(2014, 5, 5))
    coach_api.post(
        f"/api/v1/groups/{group.pk}/members/", {"code": supporter.member_code}, format="json"
    )
    invitation = GroupInvitation.objects.get()
    response = client_for(supporter).post(f"/api/v1/group-invitations/{invitation.pk}/decline/")
    assert response.status_code == 204
    invitation.refresh_from_db()
    assert invitation.status == "declined"


def test_cannot_answer_someone_elses_proposal(coach_api, group, make_user):
    supporter = make_user("Sami", "Sansdemande", birth_date=date(2014, 5, 5))
    coach_api.post(
        f"/api/v1/groups/{group.pk}/members/", {"code": supporter.member_code}, format="json"
    )
    invitation = GroupInvitation.objects.get()
    other = client_for(make_user("Autre", "Personne"))
    assert other.post(f"/api/v1/group-invitations/{invitation.pk}/accept/").status_code == 404
