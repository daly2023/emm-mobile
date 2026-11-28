"""Messages : canal Administration ↔ staff créé automatiquement, et chat des groupes."""

from datetime import date

import pytest
from rest_framework.test import APIClient

from apps.access.models import Assignment, Role
from apps.accounts.services.tokens import open_session
from apps.messaging.models import Conversation
from apps.messaging.services import membership


def client_for(user) -> APIClient:
    api = APIClient()
    api.credentials(HTTP_AUTHORIZATION=f"Bearer {open_session(user, platform='web')['access']}")
    return api


@pytest.fixture
def admin_user(make_user, catalog):
    user = make_user("Leila", "Haddad")
    Assignment.objects.create(user=user, role=Role.objects.get(code="admin"))
    return user


def channel_of(user) -> Conversation:
    return Conversation.objects.get(kind="staff", staff_member=user)


# --- Canal Administration ↔ staff ---------------------------------------------------


def test_channel_is_created_when_a_staff_role_is_given(coach):
    channel = channel_of(coach)
    assert channel.title == "Administration · Karim Trabelsi"


def test_no_channel_for_an_admin_role(admin_user):
    assert not Conversation.objects.filter(kind="staff", staff_member=admin_user).exists()


def test_one_channel_even_with_two_roles(coach, season, u11):
    Assignment.objects.create(
        user=coach, role=Role.objects.get(code="staff"), category=u11, season=season
    )
    assert Conversation.objects.filter(kind="staff", staff_member=coach).count() == 1


def test_admin_and_coach_can_talk(admin_user, coach):
    channel = channel_of(coach)
    admin_api, coach_api = client_for(admin_user), client_for(coach)

    sent = admin_api.post(
        f"/api/v1/conversations/{channel.pk}/messages/", {"body": "Bonjour Karim"}, format="json"
    )
    assert sent.status_code == 201 and sent.json()["is_mine"] is True

    # Le coach voit le canal avec 1 message non lu
    conversations = coach_api.get("/api/v1/conversations/").json()
    item = next(c for c in conversations if c["id"] == str(channel.pk))
    assert item["unread"] == 1 and item["subtitle"] == "L'équipe admin du club"
    assert item["last_message"]["body"] == "Bonjour Karim"

    messages = coach_api.get(f"/api/v1/conversations/{channel.pk}/messages/").json()
    assert messages[0]["sender"]["name"] == "Leila Haddad" and messages[0]["is_mine"] is False

    coach_api.post(f"/api/v1/conversations/{channel.pk}/read/")
    coach_api.post(
        f"/api/v1/conversations/{channel.pk}/messages/", {"body": "Bonjour !"}, format="json"
    )
    admin_item = next(
        c for c in admin_api.get("/api/v1/conversations/").json() if c["id"] == str(channel.pk)
    )
    assert admin_item["unread"] == 1
    assert admin_item["subtitle"] == "Coach"


def test_every_admin_sees_every_staff_channel(make_user, admin_user, coach):
    other_admin = make_user("Directeur", "Club")
    Assignment.objects.create(user=other_admin, role=Role.objects.get(code="directeur"))
    ids = [c["id"] for c in client_for(other_admin).get("/api/v1/conversations/").json()]
    assert str(channel_of(coach).pk) in ids


def test_coach_who_leaves_loses_access_but_history_stays(admin_user, coach):
    channel = channel_of(coach)
    client_for(admin_user).post(
        f"/api/v1/conversations/{channel.pk}/messages/", {"body": "Merci"}, format="json"
    )
    Assignment.objects.get(user=coach).end(on=date(2020, 1, 1))

    assert client_for(coach).get(f"/api/v1/conversations/{channel.pk}/messages/").status_code == 404
    history = client_for(admin_user).get(f"/api/v1/conversations/{channel.pk}/messages/").json()
    assert history[0]["body"] == "Merci"


def test_a_supporter_cannot_read_a_staff_channel(make_user, coach):
    api = client_for(make_user("Simple", "Supporter"))
    assert api.get(f"/api/v1/conversations/{channel_of(coach).pk}/messages/").status_code == 404


def test_channels_are_created_for_roles_given_before_this_feature(admin_user, coach):
    Conversation.objects.filter(kind="staff").delete()  # comme avant la fonction
    ids = [c["id"] for c in client_for(admin_user).get("/api/v1/conversations/").json()]
    assert str(channel_of(coach).pk) in ids


# --- Chat des groupes ---------------------------------------------------------------------


def test_group_chat_between_coach_and_player(group, coach, registered_player, make_user, u13):
    user = make_user("Youssef", "Jlassi")
    player = registered_player(u13, user=user)
    membership.add_by_code(group, player.member_code, by=coach)

    client_for(coach).post(
        f"/api/v1/conversations/{group.pk}/messages/", {"body": "Entraînement 18h"}, format="json"
    )
    player_api = client_for(user)
    messages = player_api.get(f"/api/v1/conversations/{group.pk}/messages/").json()
    assert [m["body"] for m in messages] == ["Entraînement 18h"]
    assert (
        player_api.post(
            f"/api/v1/conversations/{group.pk}/messages/", {"body": "Présent"}, format="json"
        ).status_code
        == 201
    )


def test_admin_does_not_read_category_groups(admin_user, group):
    api = client_for(admin_user)
    assert api.get(f"/api/v1/conversations/{group.pk}/messages/").status_code == 404
    assert str(group.pk) not in [c["id"] for c in api.get("/api/v1/conversations/").json()]


def test_removed_player_can_no_longer_read_the_group(
    group, coach, registered_player, make_user, u13
):
    user = make_user("Youssef", "Jlassi")
    player = registered_player(u13, user=user)
    membership.add_by_code(group, player.member_code, by=coach)
    membership.remove_player(group, player, by=coach)
    assert client_for(user).get(f"/api/v1/conversations/{group.pk}/messages/").status_code == 404


def test_message_is_sent_even_if_realtime_is_down(coach, group, monkeypatch):
    """Redis arrêté : le message est quand même enregistré et l'envoi réussit."""

    class BrokenLayer:
        async def group_send(self, *args, **kwargs):
            raise ConnectionError("Redis indisponible")

    monkeypatch.setattr(
        "apps.messaging.realtime.broadcast.get_channel_layer", lambda: BrokenLayer()
    )
    api = client_for(coach)
    with __import__("django.test", fromlist=["TestCase"]).TestCase.captureOnCommitCallbacks(
        execute=True
    ):
        response = api.post(
            f"/api/v1/conversations/{group.pk}/messages/", {"body": "Salut"}, format="json"
        )
    assert response.status_code == 201
    assert group.messages.filter(body="Salut").exists()


def test_empty_message_is_refused(coach, group):
    response = client_for(coach).post(
        f"/api/v1/conversations/{group.pk}/messages/", {"body": "   "}, format="json"
    )
    assert response.status_code == 400


def test_polling_returns_only_new_messages(coach, group):
    api = client_for(coach)
    first = api.post(
        f"/api/v1/conversations/{group.pk}/messages/", {"body": "Un"}, format="json"
    ).json()
    api.post(f"/api/v1/conversations/{group.pk}/messages/", {"body": "Deux"}, format="json")
    new = api.get(
        f"/api/v1/conversations/{group.pk}/messages/", {"after": first["created_at"]}
    ).json()
    assert [m["body"] for m in new] == ["Deux"]
