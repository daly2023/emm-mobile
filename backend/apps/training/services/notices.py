"""Prévenir la famille quand un joueur est noté absent ou malade (§4.5).

- Destinataires : le joueur lui-même s'il a un compte, et ses parents approuvés.
- Une seule notification par joueur et par séance : si le coach corrige la feuille, elle est
  mise à jour (Absent → Malade) ou devient « Finalement noté présent » (Absent → Présent).
- Rien n'est envoyé pour Présent ou Retard, ni quand le coach réenregistre la même chose.
"""

from django.utils import timezone

from apps.members.models import ParentLink
from apps.notifications.models import Notification
from apps.notifications.services.notify import notify

from ..models import Attendance

CONCERNED = {Attendance.Status.ABSENT, Attendance.Status.SICK}

_DAYS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
_MONTHS = [
    "janv.",
    "févr.",
    "mars",
    "avr.",
    "mai",
    "juin",
    "juil.",
    "août",
    "sept.",
    "oct.",
    "nov.",
    "déc.",
]
_AT = {"training": "à l'entraînement", "match": "au match", "meeting": "à la réunion"}
_STATUS = {"P": "présent", "R": "en retard", "M": "malade", "A": "absent"}


def _when(session) -> str:
    """« à l'entraînement du samedi 30 nov. à 18:00 »"""
    d = timezone.localtime(session.starts_at)
    day = f"{_DAYS[d.weekday()]} {d.day} {_MONTHS[d.month - 1]}"
    return f"{_AT.get(session.type, 'à la séance')} du {day} à {d:%H:%M}"


def family_of(player) -> list[tuple]:
    """(compte, est_le_joueur) : le joueur s'il a un compte, puis ses parents approuvés."""
    people = []
    if player.user_id:
        people.append((player.user, True))
    links = ParentLink.objects.filter(
        player=player, status=ParentLink.Status.APPROVED
    ).select_related("parent")
    people += [(link.parent, False) for link in links if link.parent_id != player.user_id]
    return people


def _texts(attendance: Attendance, *, is_self: bool, corrected: bool) -> tuple[str, str]:
    player, status = attendance.player, attendance.status
    who = "Tu as" if is_self else f"{player.first_name} a"
    label = _STATUS[status]
    if status in CONCERNED and attendance.justified:
        label += " (justifié)"
    when = _when(attendance.session)

    if corrected:
        title = "Présence corrigée" if is_self else f"Présence corrigée · {player.first_name}"
        who = "tu as" if is_self else f"{player.first_name} a"
        return title, f"Finalement, {who} été noté {label} {when}."

    kind = "Absence" if status == Attendance.Status.ABSENT else "Maladie"
    title = f"{kind} enregistrée" if is_self else f"{kind} · {player.first_name}"
    body = f"{who} été noté {label} {when}."
    if status == Attendance.Status.SICK:
        body += " Prompt rétablissement !"
    return title, body


def notify_attendance(attendance: Attendance, previous: tuple | None) -> int:
    """À appeler après l'enregistrement d'une présence. `previous` = (statut, justifié) avant
    la modification, ou None si le joueur n'était pas encore noté. Renvoie le nombre de
    personnes prévenues."""
    current = (attendance.status, attendance.justified)
    if previous == current:
        return 0
    concerned = attendance.status in CONCERNED
    was_concerned = previous is not None and previous[0] in CONCERNED
    if not concerned and not was_concerned:
        return 0

    session, player = attendance.session, attendance.player
    ref = f"attendance:{session.pk}:{player.pk}"
    data = {
        "group_id": str(session.group_id),
        "session_id": str(session.pk),
        "player_id": player.player_id,
    }
    sent = 0
    for user, is_self in family_of(player):
        if not concerned and not Notification.objects.filter(user=user, ref=ref).exists():
            continue  # jamais prévenu de l'absence : pas besoin de corriger
        title, body = _texts(attendance, is_self=is_self, corrected=not concerned)
        notify(
            user,
            kind=Notification.Kind.ATTENDANCE,
            title=title,
            body=body,
            ref=ref,
            player=player,
            data=data,
        )
        sent += 1
    return sent
