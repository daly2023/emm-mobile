"""Vue des familles : le joueur et ses parents voient les séances du groupe et LEURS présences."""

from datetime import timedelta

import pytest
from django.utils import timezone

from apps.members.models import ParentLink
from apps.messaging.services import membership
from apps.training.models import Attendance, Session

from .test_attendance_api import _player, client_for


@pytest.fixture
def family(make_user, group, coach, season, u13):
    """Ali a son compte ; Sami est un enfant géré par sa mère ; Rami est un autre joueur."""
    ali_user = make_user("Ali", "Joueur")
    ali = _player("Ali", u13, season, "M-200001")
    ali.user = ali_user
    ali.save()

    mother = make_user("Mona", "Parent")
    sami = _player("Sami", u13, season, "M-200002")
    ParentLink.objects.create(
        parent=mother, player=sami, relation="mere", status=ParentLink.Status.APPROVED
    )
    rami = _player("Rami", u13, season, "M-200003")
    for p in (ali, sami, rami):
        membership.enroll(group, p, upgraded=False, by=coach)
    return {"ali_user": ali_user, "ali": ali, "mother": mother, "sami": sami, "rami": rami}


def _session(group, coach, *, days=0, hours=0):
    return Session.objects.create(
        group=group,
        season=group.season,
        starts_at=timezone.now() + timedelta(days=days, hours=hours),
        location="Stade",
        created_by=coach,
    )


def _mark(session, player, status, justified=False, note=""):
    Attendance.objects.create(
        session=session, player=player, status=status, justified=justified, note=note
    )


def _url(group):
    return f"/api/v1/groups/{group.pk}/my-attendance/"


def test_player_sees_upcoming_sessions_and_only_his_own_attendance(group, coach, family):
    past = _session(group, coach, days=-3)
    older = _session(group, coach, days=-10)
    upcoming = _session(group, coach, days=2)
    _mark(past, family["ali"], "P")
    _mark(older, family["ali"], "A", note="Note interne du coach")
    _mark(past, family["rami"], "A")

    data = client_for(family["ali_user"]).get(_url(group)).json()

    assert [s["id"] for s in data["upcoming"]] == [str(upcoming.pk)]
    assert len(data["players"]) == 1
    me = data["players"][0]
    assert me["first_name"] == "Ali" and me["relation"] == "me"
    assert me["counts"] == {"P": 1, "R": 0, "M": 0, "A": 1}
    assert me["unjustified_absences"] == 1 and me["alert"] is False
    assert [h["session_id"] for h in me["history"]] == [str(past.pk), str(older.pk)]
    assert "note" not in me["history"][0]  # les notes du coach restent privées


def test_parent_sees_his_child(group, coach, family):
    session = _session(group, coach, days=-1)
    _mark(session, family["sami"], "M", justified=True)

    data = client_for(family["mother"]).get(_url(group)).json()

    assert [(p["first_name"], p["relation"]) for p in data["players"]] == [("Sami", "child")]
    assert data["players"][0]["history"][0]["status"] == "M"
    assert data["players"][0]["history"][0]["justified"] is True


def test_alert_after_three_unjustified_absences(group, coach, family):
    for days in (-1, -2, -3):
        _mark(_session(group, coach, days=days), family["ali"], "A")
    me = client_for(family["ali_user"]).get(_url(group)).json()["players"][0]
    assert me["unjustified_absences"] == 3 and me["alert"] is True


def test_outsiders_cannot_see_the_group(make_user, group, family):
    response = client_for(make_user("Simple", "Supporter")).get(_url(group))
    assert response.status_code == 404


def test_coach_gets_sessions_but_no_family_players(group, coach, family):
    _session(group, coach, days=1)
    data = client_for(coach).get(_url(group)).json()
    assert len(data["upcoming"]) == 1 and data["players"] == []


def test_finished_sessions_of_today_are_not_upcoming(group, coach, family):
    """Une séance terminée (même aujourd'hui) n'est plus « prochaine » ; une séance en cours oui."""
    _session(group, coach, hours=-3)  # finie il y a 1 h 30
    in_progress = _session(group, coach, hours=-1)  # finit dans 30 min
    later = _session(group, coach, hours=2)
    data = client_for(family["ali_user"]).get(_url(group)).json()
    assert [s["id"] for s in data["upcoming"]] == [str(in_progress.pk), str(later.pk)]
