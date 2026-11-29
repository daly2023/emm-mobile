"""Prévenir une personne : LE point d'entrée de toutes les notifications du club.

Aujourd'hui : enregistrée (Accueil) et poussée en temps réel si l'app est ouverte.
Plus tard : envoyée aussi en notification push (Firebase), ici, sans rien changer ailleurs.
"""

import logging

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.db import transaction
from django.utils import timezone

from apps.messaging.realtime.consumers import user_group

from ..models import Notification

logger = logging.getLogger(__name__)


def notify(user, *, kind, title, body, ref="", player=None, data=None) -> Notification:
    """Crée la notification, ou met à jour celle du même événement (`ref`) : elle redevient
    alors non lue et remonte en tête."""
    fields = {
        "kind": kind,
        "title": title[:120],
        "body": body[:500],
        "player": player,
        "data": data or {},
        "sent_at": timezone.now(),
        "read_at": None,
    }
    if ref:
        notification, _ = Notification.objects.update_or_create(user=user, ref=ref, defaults=fields)
    else:
        notification = Notification.objects.create(user=user, **fields)
    _push_realtime(notification)
    return notification


def payload(notification: Notification) -> dict:
    from ..serializers.notifications import NotificationSerializer

    return {
        "type": "notification.new",
        "notification": dict(NotificationSerializer(notification).data),
    }


def _push_realtime(notification: Notification) -> None:
    layer = get_channel_layer()
    if layer is None:
        return
    event = {"type": "chat.event", "payload": payload(notification)}

    def _send():
        try:
            async_to_sync(layer.group_send)(user_group(notification.user_id), event)
        except Exception:  # noqa: BLE001
            # Redis indisponible : la notification est enregistrée, l'app la verra au
            # prochain chargement. L'appel du coach ne doit jamais échouer pour ça.
            logger.warning("Temps réel indisponible : notification %s non poussée", notification.pk)

    transaction.on_commit(_send)


def unread_count(user) -> int:
    return Notification.objects.filter(user=user, read_at__isnull=True).count()


def mark_read(user, ids=None) -> int:
    """Marque comme lues toutes mes notifications, ou seulement celles de `ids`."""
    qs = Notification.objects.filter(user=user, read_at__isnull=True)
    if ids is not None:
        qs = qs.filter(pk__in=ids)
    return qs.update(read_at=timezone.now())
