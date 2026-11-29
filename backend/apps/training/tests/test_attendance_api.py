"""Séances et feuille d'appel : qui crée, qui fait l'appel, la liste d'appel, l'alerte."""

from datetime import date, timedelta

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.access.models import Assignment, Role
from apps.accounts.services.tokens import open_session
from apps.members.models import Player, PlayerSeason
from apps.messaging.services import membership
from apps.training.models import Attendance, Session


def client_for(user) -> APIClient:
    api = APIClient()
    api.credentials(HTTP_AUTHORIZATION=f"Bearer {open_session(user, platform='web')['access']}")
    return api


def _player(first, category, season, code):
    player = Player.objects.create(
        first_name=first,
        last_name="Test",
        birth_date=date(2014, 1, 1),
        section=category.section,
        member_code=code,
    )
    PlayerSeason.objects.create(
        player=player, season=season, category=category, joined_at=date(2026, 8, 1)
    )
    return player


@pytest.fixture
def players(group, coach, season, u13, u11):
    """Deux joueurs U13 et un U11 surclassé dans le groupe."""
    ali = _player("Ali", u13, season, "M-100001")
    sami = _player("Sami", u13, season, "M-100002")
    petit = _player("Petit", u11, season, "M-100003")
    for p in (ali, sami, petit):
        membership.add_by_code(group, p.member_code, by=coach)
    return ali, sami, petit


def _create(api, group, **extra):
    data = {
        "type": "training",
        "starts_at": (timezone.now() + timedelta(hours=2)).isoformat(),
        "location": "Stade",
        **extra,
    }
    return api.post(f"/api/v1/groups/{group.pk}/sessions/", data, format="json")


def test_coach_creates_a_session_and_sees_it_in_upcoming(coach, group):
    api = client_for(coach)
    response = _create(api, group)
    assert response.status_code == 201
    assert response.json()["group_title"] == "Minimes U13 · 2026-27"
    upcoming = api.get("/api/v1/sessions/").json()
    assert [s["id"] for s in upcoming] == [response.json()["id"]]


def test_roster_contains_group_players_including_upgraded(coach, group, players):
    api = client_for(coach)
    session_id = _create(api, group).json()["id"]
    detail = api.get(f"/api/v1/sessions/{session_id}/").json()
    names = {line["first_name"]: line for line in detail["roster"]}
    assert set(names) == {"Ali", "Sami", "Petit"}
    assert names["Petit"]["is_upgraded"] is True
    assert all(line["status"] is None for line in detail["roster"])
    assert detail["can_mark"] is True and detail["can_manage"] is True


def test_save_the_whole_sheet(coach, group, players):
    ali, sami, petit = players
    api = client_for(coach)
    session_id = _create(api, group).json()["id"]
    sheet = {
        "entries": [
            {"player_id": ali.player_id, "status": "P"},
            {"player_id": sami.player_id, "status": "A", "justified": True, "note": "Examen"},
            {"player_id": petit.player_id, "status": "R", "justified": True},
        ]
    }
    assert api.put(f"/api/v1/sessions/{session_id}/attendance/", sheet, format="json").json() == {
        "saved": 3
    }
    detail = api.get(f"/api/v1/sessions/{session_id}/").json()
    assert detail["summary"] == {"P": 1, "R": 1, "M": 0, "A": 1}
    by_name = {line["first_name"]: line for line in detail["roster"]}
    assert by_name["Sami"]["justified"] is True and by_name["Sami"]["note"] == "Examen"
    assert by_name["Petit"]["justified"] is False  # « justifié » n'a pas de sens pour un retard


def test_sheet_can_be_corrected(coach, group, players):
    ali, _, _ = players
    api = client_for(coach)
    session_id = _create(api, group).json()["id"]
    api.put(
        f"/api/v1/sessions/{session_id}/attendance/",
        {"entries": [{"player_id": ali.player_id, "status": "A"}]},
        format="json",
    )
    api.put(
        f"/api/v1/sessions/{session_id}/attendance/",
        {"entries": [{"player_id": ali.player_id, "status": "P"}]},
        format="json",
    )
    assert Attendance.objects.get().status == "P"  # une seule ligne, mise à jour


def test_player_outside_the_group_is_refused(coach, group, players, season, u13):
    stranger = _player("Inconnu", u13, season, "M-100009")
    api = client_for(coach)
    session_id = _create(api, group).json()["id"]
    response = api.put(
        f"/api/v1/sessions/{session_id}/attendance/",
        {"entries": [{"player_id": stranger.player_id, "status": "P"}]},
        format="json",
    )
    assert response.status_code == 400 and response.json()["code"] == "not_in_group"


def test_alert_after_three_unjustified_absences(coach, group, players):
    ali, _, _ = players
    api = client_for(coach)
    for day in range(3):
        sid = _create(
            api, group, starts_at=(timezone.now() - timedelta(days=day + 1)).isoformat()
        ).json()["id"]
        api.put(
            f"/api/v1/sessions/{sid}/attendance/",
            {"entries": [{"player_id": ali.player_id, "status": "A"}]},
            format="json",
        )
    detail = api.get(f"/api/v1/sessions/{_create(api, group).json()['id']}/").json()
    line = next(line for line in detail["roster"] if line["first_name"] == "Ali")
    assert line["unjustified_absences"] == 3 and line["alert"] is True


def test_staff_marks_attendance_but_cannot_create_sessions(
    make_user, coach, group, players, season, u13
):
    staff = make_user("Adjoint", "Coach")
    Assignment.objects.create(
        user=staff, role=Role.objects.get(code="staff"), category=u13, season=season
    )
    session_id = _create(client_for(coach), group).json()["id"]
    api = client_for(staff)
    assert _create(api, group).status_code == 403
    ali = players[0]
    response = api.put(
        f"/api/v1/sessions/{session_id}/attendance/",
        {"entries": [{"player_id": ali.player_id, "status": "P"}]},
        format="json",
    )
    assert response.status_code == 200


def test_other_categories_and_players_see_nothing(make_user, coach, group, players, season, u15):
    other_coach = make_user("Autre", "Coach")
    Assignment.objects.create(
        user=other_coach, role=Role.objects.get(code="coach"), category=u15, season=season
    )
    session_id = _create(client_for(coach), group).json()["id"]
    assert client_for(other_coach).get(f"/api/v1/sessions/{session_id}/").status_code == 404
    assert client_for(make_user("Simple", "Supporter")).get("/api/v1/sessions/").json() == []


def test_coach_can_delete_a_session(coach, group):
    api = client_for(coach)
    session_id = _create(api, group).json()["id"]
    assert api.delete(f"/api/v1/sessions/{session_id}/").status_code == 204
    assert not Session.objects.exists()


def test_end_must_be_after_start(coach, group):
    start = timezone.now() + timedelta(hours=2)
    response = _create(
        client_for(coach),
        group,
        starts_at=start.isoformat(),
        ends_at=(start - timedelta(hours=1)).isoformat(),
    )
    assert response.status_code == 400 and "ends_at" in response.json()["fields"]


def test_sessions_of_a_group_cannot_overlap(coach, group):
    """Une seule séance à la fois : la suivante commence au plus tôt à la fin de la précédente."""
    api = client_for(coach)
    start = (timezone.now() + timedelta(days=1)).replace(hour=10, minute=0, second=0, microsecond=0)
    end = start + timedelta(minutes=90)
    assert (
        _create(api, group, starts_at=start.isoformat(), ends_at=end.isoformat()).status_code == 201
    )

    same_time = _create(api, group, starts_at=start.isoformat(), ends_at=end.isoformat())
    assert same_time.status_code == 400
    assert same_time.json()["code"] == "overlap"
    assert "à partir de" in same_time.json()["message"]

    inside = start + timedelta(minutes=30)
    assert _create(api, group, starts_at=inside.isoformat()).status_code == 400
    before = start - timedelta(minutes=60)  # 09:00 → 10:30 sans fin donnée (90 min par défaut)
    assert _create(api, group, starts_at=before.isoformat()).status_code == 400

    # Juste à la fin de la précédente : accepté
    assert _create(api, group, starts_at=end.isoformat()).status_code == 201
    assert Session.objects.count() == 2


def test_other_groups_can_have_sessions_at_the_same_time(coach, group, u13):
    from apps.messaging.services.groups import create_group

    other = create_group(coach, category=u13, title="Minimes U13 B")
    api = client_for(coach)
    start = (timezone.now() + timedelta(days=1)).isoformat()
    assert _create(api, group, starts_at=start).status_code == 201
    assert _create(api, other, starts_at=start).status_code == 201


def test_default_duration_is_90_minutes(coach, group):
    response = _create(client_for(coach), group)
    session = Session.objects.get(pk=response.json()["id"])
    assert session.ends_at - session.starts_at == timedelta(minutes=90)
