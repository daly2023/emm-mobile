"""Pousser un nouveau message, en temps réel, à toutes les personnes qui y ont accès."""

import logging

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.db import transaction
from django.db.models import Q
from rest_framework import serializers

from apps.access.models import Assignment
from apps.access.services import has_perm
from apps.accounts.models import User

from ..models import Conversation, Message
from ..services.staff_channels import ADMIN_ROLES, is_staff_member
from .consumers import user_group

logger = logging.getLogger(__name__)


def recipients(conversation: Conversation) -> set:
    """Identifiants des personnes qui peuvent lire la conversation."""
    if conversation.kind == Conversation.Kind.STAFF:
        admins = set(
            Assignment.objects.active()
            .filter(role__code__in=ADMIN_ROLES)
            .values_list("user_id", flat=True)
        )
        admins |= set(User.objects.filter(is_superuser=True).values_list("pk", flat=True))
        member = conversation.staff_member
        if member and is_staff_member(member):
            admins.add(member.pk)
        return admins

    # Groupe : joueurs et parents participants + staff qui gère la catégorie
    ids = set(
        conversation.participants.filter(
            left_at__isnull=True, member_role__in=["player", "parent"]
        ).values_list("user_id", flat=True)
    )
    candidates = (
        Assignment.objects.active()
        .filter(
            Q(category=conversation.category)
            | Q(category__isnull=True, section=conversation.section)
            | Q(section__isnull=True)
        )
        .select_related("user")
    )
    for assignment in candidates:
        if assignment.user_id not in ids and has_perm(
            assignment.user, "chat.manage_group", category=conversation.category
        ):
            ids.add(assignment.user_id)
    return ids


def message_payload(message: Message) -> dict:
    return {
        "type": "message.new",
        "conversation_id": str(message.conversation_id),
        "message": {
            "id": str(message.pk),
            "kind": message.kind,
            "body": message.body,
            "is_important": message.is_important,
            # Même format de date que l'API REST
            "created_at": serializers.DateTimeField().to_representation(message.created_at),
            "sender": (
                {"id": str(message.sender_id), "name": message.sender.get_full_name()}
                if message.sender
                else None
            ),
        },
    }


def broadcast_message(message: Message) -> None:
    """Après l'enregistrement en base, pousse le message à chaque destinataire connecté."""
    layer = get_channel_layer()
    if layer is None:
        return
    payload = message_payload(message)
    targets = recipients(message.conversation)

    def _send():
        try:
            for user_id in targets:
                async_to_sync(layer.group_send)(
                    user_group(user_id), {"type": "chat.event", "payload": payload}
                )
        except Exception:  # noqa: BLE001
            # Redis indisponible : le message est déjà enregistré, l'app le récupérera
            # par sa vérification de secours. L'envoi ne doit jamais échouer pour ça.
            logger.warning("Temps réel indisponible : message %s non poussé", message.pk)

    transaction.on_commit(_send)
