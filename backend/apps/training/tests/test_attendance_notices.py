"""La famille est prévenue quand le joueur est noté absent ou malade."""

from datetime import timedelta

import pytest
from django.utils import timezone

from apps.members.models import ParentLink
from apps.messaging.services import membership
from apps.notifications.models import Notification
from apps.training.models import Session

from .test_attendance_api import _player, client_for


@pytest.fixture
def family(make_user, group, coach, season, u13):
    """Ali a son compte ; Sami est un enfant géré par ses deux parents."""
    ali_user = make_user("Ali", "Joueur")
    ali = _player("Ali", u13, season, "M-300001")
    ali.user = ali_user
    ali.save()
    mother, father = make_user("Mona", "Parent"), make_user("Hedi", "Parent")
    sami = _player("Sami", u13, season, "M-300002")
    for parent, relation in ((mother, "mere"), (father, "pere")):
        ParentLink.objects.create(
            parent=parent, player=sami, relation=relation, status=ParentLink.Status.APPROVED
        )
    pending = make_user("Pas", "Valide")
    ParentLink.objects.create(parent=pending, player=sami, relation="tuteur")
    for p in (ali, sami):
        membership.enroll(group, p, upgraded=False, by=coach)
    return {
        "ali_user": ali_user,
        "ali": ali,
        "mother": mother,
        "father": father,
        "pending": pending,
        "sami": sami,
    }


@pytest.fixture
def session(group, coach):
    start = timezone.localtime().replace(hour=18, minute=0) + timedelta(days=1)
    return Session.objects.create(
        group=group, season=group.season, starts_at=start, created_by=coach
    )


def _sheet(coach, session, *entries):
    data = {
        "entries": [
            {"player_id": p.player_id, "status": status, "justified": justified}
            for p, status, justified in entries
        ]
    }
    response = client_for(coach).put(
        f"/api/v1/sessions/{session.pk}/attendance/", data, format="json"
    )
    assert response.status_code == 200


def test_parents_are_told_when_child_is_absent(coach, session, family):
    _sheet(coach, session, (family["sami"], "A", False), (family["ali"], "P", False))

    for parent in (family["mother"], family["father"]):
        n = Notification.objects.get(user=parent)
        assert n.title == "Absence · Sami"
        assert n.body.startswith("Sami a été noté absent à l'entraînement du ")
        assert n.body.endswith(" à 18:00.")
        assert n.data["group_id"] == str(session.group_id)
    assert not Notification.objects.filter(user=family["pending"]).exists()  # lien non validé
    assert not Notification.objects.filter(user=family["ali_user"]).exists()  # présent


def test_player_with_account_is_told_directly(coach, session, family):
    _sheet(coach, session, (family["ali"], "M", True))
    n = Notification.objects.get(user=family["ali_user"])
    assert n.title == "Maladie enregistrée"
    assert n.body.startswith("Tu as été noté malade (justifié) à l'entraînement")
    assert n.body.endswith("Prompt rétablissement !")


def test_correction_updates_the_same_notification(coach, session, family):
    mother = family["mother"]
    _sheet(coach, session, (family["sami"], "A", False))
    Notification.objects.filter(user=mother).update(read_at=timezone.now())

    _sheet(coach, session, (family["sami"], "M", True))
    n = Notification.objects.get(user=mother)  # toujours une seule
    assert n.title == "Maladie · Sami" and "malade (justifié)" in n.body
    assert n.read_at is None  # redevient non lue

    _sheet(coach, session, (family["sami"], "P", False))
    n = Notification.objects.get(user=mother)
    assert n.title == "Présence corrigée · Sami"
    assert n.body.startswith("Finalement, Sami a été noté présent")


def test_saving_the_same_sheet_twice_sends_nothing_new(coach, session, family):
    _sheet(coach, session, (family["sami"], "A", False))
    first = Notification.objects.get(user=family["mother"])
    _sheet(coach, session, (family["sami"], "A", False))
    again = Notification.objects.get(user=family["mother"])
    assert again.sent_at == first.sent_at


def test_present_or_late_sends_nothing(coach, session, family):
    _sheet(coach, session, (family["sami"], "R", False), (family["ali"], "P", False))
    assert Notification.objects.count() == 0


def test_notifications_api(coach, session, family):
    _sheet(coach, session, (family["sami"], "A", False))
    api = client_for(family["mother"])
    data = api.get("/api/v1/notifications/").json()
    assert data["unread"] == 1
    assert data["results"][0]["title"] == "Absence · Sami"
    assert data["results"][0]["is_read"] is False

    assert api.post("/api/v1/notifications/read/", {}, format="json").json() == {"unread": 0}
    assert api.get("/api/v1/notifications/").json()["results"][0]["is_read"] is True
    # Chacun ne voit que les siennes
    assert client_for(family["ali_user"]).get("/api/v1/notifications/").json()["results"] == []
