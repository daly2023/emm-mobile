"""Ce que voient les familles (joueur et parents) : les séances du groupe et LEURS présences.

Une famille ne voit jamais les présences des autres joueurs, ni les notes du coach.
"""

from dataclasses import dataclass, field

from django.db.models import Q
from django.utils import timezone

from apps.members.models import Player
from apps.messaging.models import Participant

from ..models import Attendance
from ..models.session import DEFAULT_DURATION
from .attendance import ALERT_UNJUSTIFIED_ABSENCES, unjustified_absences

UPCOMING_LIMIT = 10
HISTORY_LIMIT = 30


@dataclass
class PlayerAttendance:
    player: Player
    relation: str  # "me" (le joueur lui-même) ou "child" (mon enfant)
    counts: dict
    unjustified_absences: int
    history: list = field(default_factory=list)

    @property
    def alert(self) -> bool:
        return self.unjustified_absences >= ALERT_UNJUSTIFIED_ABSENCES


def my_players(group, user) -> list[tuple[Player, str]]:
    """Les joueurs du groupe qui me concernent : moi-même, ou mes enfants."""
    rows = (
        Participant.objects.filter(
            conversation=group,
            user=user,
            left_at__isnull=True,
            player__isnull=False,
            member_role__in=[Participant.Role.PLAYER, Participant.Role.PARENT],
        )
        .select_related("player")
        .order_by("player__first_name")
    )
    seen, result = set(), []
    for row in rows:
        if row.player_id in seen:
            continue
        seen.add(row.player_id)
        relation = "me" if row.member_role == Participant.Role.PLAYER else "child"
        result.append((row.player, relation))
    return result


def upcoming_sessions(group):
    """Prochaines séances : celles qui ne sont pas encore terminées (une séance en cours
    reste affichée jusqu'à sa fin)."""
    now = timezone.now()
    not_finished = Q(ends_at__gt=now) | Q(
        ends_at__isnull=True, starts_at__gt=now - DEFAULT_DURATION
    )
    return group.sessions.filter(not_finished).order_by("starts_at")[:UPCOMING_LIMIT]


def player_attendance(group, player: Player, relation: str) -> PlayerAttendance:
    marks = Attendance.objects.filter(
        player=player, session__group=group, session__season=group.season
    ).select_related("session")
    counts = {"P": 0, "R": 0, "M": 0, "A": 0}
    for status in marks.values_list("status", flat=True):
        counts[status] += 1
    history = list(marks.order_by("-session__starts_at")[:HISTORY_LIMIT])
    return PlayerAttendance(
        player=player,
        relation=relation,
        counts=counts,
        unjustified_absences=unjustified_absences([player.pk], group.season).get(player.pk, 0),
        history=history,
    )


def family_view(group, user) -> dict:
    return {
        "upcoming": list(upcoming_sessions(group)),
        "players": [player_attendance(group, p, rel) for p, rel in my_players(group, user)],
    }
