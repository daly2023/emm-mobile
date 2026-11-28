"""Messages : qui peut lire, qui peut écrire, envoyer, marquer comme lu (§4.6).

- Groupe de catégorie : staff de la catégorie, joueurs et parents lisent et écrivent
  (lecture seule une fois la saison clôturée).
- Administration ↔ staff : l'équipe admin et le membre du staff lisent et écrivent.

L'admin du club ne lit PAS les groupes des catégories : il n'en fait pas partie.
"""

from django.db.models import Max
from django.utils import timezone

from apps.common.api.errors import ApiError

from ..models import Conversation, Message, Participant
from .access import can_view, visible_groups
from .staff_channels import (
    ensure_channel,
    ensure_channels_for_current_staff,
    is_admin_team,
    is_staff_member,
)

MAX_PAGE = 50


def can_read(user, conversation: Conversation) -> bool:
    if conversation.kind == Conversation.Kind.GROUP:
        return can_view(user, conversation)
    if conversation.kind == Conversation.Kind.STAFF:
        if is_admin_team(user):
            return True
        return conversation.staff_member_id == user.pk and is_staff_member(user)
    return False


def can_post(user, conversation: Conversation) -> bool:
    if conversation.is_read_only or not can_read(user, conversation):
        return False
    return True


def conversations_for(user) -> list[Conversation]:
    """Toutes les conversations de la personne, la plus récemment active en premier."""
    conversations = list(visible_groups(user))

    if is_admin_team(user):
        ensure_channels_for_current_staff()
        conversations += list(
            Conversation.objects.filter(kind=Conversation.Kind.STAFF).select_related("staff_member")
        )
    elif is_staff_member(user):
        conversations.append(ensure_channel(user))

    last = dict(
        Message.objects.filter(conversation__in=conversations, deleted_at__isnull=True)
        .values_list("conversation_id")
        .annotate(at=Max("created_at"))
    )
    return sorted(conversations, key=lambda c: last.get(c.pk) or c.created_at, reverse=True)


def _participant(user, conversation: Conversation) -> Participant:
    participant = conversation.participants.filter(user=user, left_at__isnull=True).first()
    if participant is None:
        # Staff, admin ou membre du staff : ligne créée à la première lecture (accusés de lecture)
        participant = Participant.objects.create(
            conversation=conversation, user=user, member_role=Participant.Role.STAFF
        )
    return participant


def unread_count(user, conversation: Conversation) -> int:
    participant = conversation.participants.filter(user=user, left_at__isnull=True).first()
    messages = conversation.messages.filter(deleted_at__isnull=True).exclude(sender=user)
    if participant and participant.last_read_at:
        messages = messages.filter(created_at__gt=participant.last_read_at)
    return messages.count()


def last_message(conversation: Conversation) -> Message | None:
    return (
        conversation.messages.filter(deleted_at__isnull=True)
        .select_related("sender")
        .order_by("-created_at")
        .first()
    )


def list_messages(conversation: Conversation, *, after=None, before=None) -> list[Message]:
    messages = conversation.messages.filter(deleted_at__isnull=True).select_related("sender")
    if after:
        return list(messages.filter(created_at__gt=after).order_by("created_at")[:MAX_PAGE])
    if before:
        messages = messages.filter(created_at__lt=before)
    return list(reversed(messages.order_by("-created_at")[:MAX_PAGE]))


def send(user, conversation: Conversation, body: str) -> Message:
    body = (body or "").strip()
    if not body:
        raise ApiError("empty_message", "Le message est vide.")
    if not can_post(user, conversation):
        raise ApiError(
            "forbidden", "Tu ne peux pas écrire dans cette conversation.", status_code=403
        )
    message = Message.objects.create(conversation=conversation, sender=user, body=body[:4000])
    mark_read(user, conversation)

    from ..realtime.broadcast import broadcast_message

    broadcast_message(message)  # poussé instantanément aux personnes connectées
    return message


def mark_read(user, conversation: Conversation) -> None:
    participant = _participant(user, conversation)
    participant.last_read_at = timezone.now()
    participant.save(update_fields=["last_read_at", "updated_at"])


def subtitle_for(user, conversation: Conversation) -> str:
    if conversation.kind == Conversation.Kind.GROUP:
        category = conversation.category
        return f"{category.name_fr} {category.code} · {conversation.season.name}"
    if conversation.kind == Conversation.Kind.STAFF:
        if conversation.staff_member_id == user.pk:
            return "L'équipe admin du club"
        roles = ", ".join(
            sorted(
                {
                    a.role.name_fr
                    for a in conversation.staff_member.assignments.active().select_related("role")
                }
            )
        )
        return roles or "Plus de rôle staff"
    return ""
