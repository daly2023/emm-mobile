"""Temps réel : connexion WebSocket et message poussé instantanément aux bonnes personnes."""

from datetime import date

import pytest
from asgiref.sync import async_to_sync
from channels.testing import WebsocketCommunicator

from apps.access.models import Assignment, Role
from apps.accounts.models import Device
from apps.accounts.services.tokens import open_session, revoke_device
from apps.messaging.models import Conversation
from apps.messaging.realtime.broadcast import recipients
from apps.messaging.services import chat, membership
from config.asgi import application

pytestmark = pytest.mark.django_db(transaction=True)


def token_for(user) -> str:
    return open_session(user, platform="web")["access"]


async def _connect(token: str | None):
    path = f"/ws/chat/?token={token}" if token else "/ws/chat/"
    communicator = WebsocketCommunicator(application, path)
    connected, code = await communicator.connect()
    return communicator, connected, code


def test_connection_without_token_is_refused(db):
    async def run():
        communicator, connected, code = await _connect(None)
        assert not connected and code == 4401
        await communicator.disconnect()

    async_to_sync(run)()


def test_connection_with_a_revoked_device_is_refused(make_user):
    user = make_user()
    token = token_for(user)
    revoke_device(Device.objects.get(user=user))

    async def run():
        communicator, connected, code = await _connect(token)
        assert not connected and code == 4401
        await communicator.disconnect()

    async_to_sync(run)()


def test_ping_pong(make_user):
    token = token_for(make_user())

    async def run():
        communicator, connected, _ = await _connect(token)
        assert connected
        await communicator.send_json_to({"type": "ping"})
        assert await communicator.receive_json_from() == {"type": "pong"}
        await communicator.disconnect()

    async_to_sync(run)()


def test_admin_message_reaches_the_coach_instantly(make_user, coach):
    admin = make_user("Leila", "Haddad")
    Assignment.objects.create(user=admin, role=Role.objects.get(code="admin"))
    channel = Conversation.objects.get(kind="staff", staff_member=coach)
    coach_token = token_for(coach)

    async def run():
        communicator, connected, _ = await _connect(coach_token)
        assert connected
        from channels.db import database_sync_to_async

        await database_sync_to_async(chat.send)(admin, channel, "Réunion lundi 18h")
        event = await communicator.receive_json_from(timeout=3)
        assert event["type"] == "message.new"
        assert event["conversation_id"] == str(channel.pk)
        assert event["message"]["body"] == "Réunion lundi 18h"
        assert event["message"]["sender"]["name"] == "Leila Haddad"
        await communicator.disconnect()

    async_to_sync(run)()


def test_recipients_of_a_group_and_of_a_staff_channel(
    make_user, coach, group, registered_player, u13
):
    player_user = make_user("Youssef", "Jlassi")
    player = registered_player(u13, user=player_user)
    membership.add_by_code(group, player.member_code, by=coach)
    outsider = make_user("Simple", "Supporter")
    admin = make_user("Leila", "Haddad")
    Assignment.objects.create(user=admin, role=Role.objects.get(code="admin"))

    group_targets = recipients(group)
    assert {coach.pk, player_user.pk} <= group_targets
    assert outsider.pk not in group_targets
    assert admin.pk not in group_targets  # l'admin ne lit pas les groupes

    channel = Conversation.objects.get(kind="staff", staff_member=coach)
    assert recipients(channel) == {admin.pk, coach.pk}

    Assignment.objects.get(user=coach, role__code="coach").end(on=date(2020, 1, 1))
    assert coach.pk not in recipients(channel)  # le coach parti ne reçoit plus rien
