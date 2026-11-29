"""Planning et feuille d'appel (§4.5).

- La liste d'appel = les joueurs actuellement dans le groupe (surclassés compris), plus ceux
  déjà notés sur cette séance (l'historique ne disparaît pas si un joueur quitte le groupe).
- À partir de 3 absences non justifiées dans la saison, le joueur est signalé au coach.
"""

from dataclasses import dataclass

from django.db import transaction

from apps.common.api.errors import ApiError
from apps.members.models import Player

from ..models import Attendance, Session
from .notices import notify_attendance

ALERT_UNJUSTIFIED_ABSENCES = 3


@dataclass
class RosterLine:
    player: Player
    is_upgraded: bool
    attendance: Attendance | None
    unjustified_absences: int

    @property
    def alert(self) -> bool:
        return self.unjustified_absences >= ALERT_UNJUSTIFIED_ABSENCES


def create_session(group, *, by, **fields) -> Session:
    if group.is_read_only:
        raise ApiError("read_only", "Ce groupe est archivé (saison clôturée).")
    other = Session.overlapping(group, fields["starts_at"], fields.get("ends_at"))
    if other:
        raise ApiError("overlap", other.overlap_message())
    return Session.objects.create(group=group, season=group.season, created_by=by, **fields)


def unjustified_absences(player_ids, season) -> dict:
    """Nombre d'absences non justifiées dans la saison, par joueur."""
    counts = {}
    rows = Attendance.objects.filter(
        player_id__in=player_ids,
        session__season=season,
        status=Attendance.Status.ABSENT,
        justified=False,
    ).values_list("player_id", flat=True)
    for player_id in rows:
        counts[player_id] = counts.get(player_id, 0) + 1
    return counts


def roster(session: Session) -> list[RosterLine]:
    group = session.group
    memberships = {
        gp.player_id: gp
        for gp in group.group_players.filter(left_at__isnull=True).select_related("player")
    }
    marked = {a.player_id: a for a in session.attendances.select_related("player")}
    players = {pid: gp.player for pid, gp in memberships.items()}
    players.update({pid: a.player for pid, a in marked.items()})

    absences = unjustified_absences(players.keys(), session.season)
    lines = [
        RosterLine(
            player=player,
            is_upgraded=memberships[pid].is_upgraded if pid in memberships else False,
            attendance=marked.get(pid),
            unjustified_absences=absences.get(pid, 0),
        )
        for pid, player in players.items()
    ]
    return sorted(lines, key=lambda line: (line.player.last_name, line.player.first_name))


@transaction.atomic
def save_sheet(session: Session, entries: list[dict], *, by) -> int:
    """Enregistre toute la feuille d'appel. Seuls les joueurs de la liste d'appel sont acceptés."""
    if session.group.is_read_only:
        raise ApiError("read_only", "Ce groupe est archivé (saison clôturée).")
    allowed = {line.player.player_id: line.player for line in roster(session)}
    saved = 0
    for entry in entries:
        player = allowed.get(entry["player_id"])
        if player is None:
            raise ApiError("not_in_group", f"{entry['player_id']} n'est pas dans ce groupe.")
        status = entry["status"]
        existing = Attendance.objects.filter(session=session, player=player).first()
        previous = (existing.status, existing.justified) if existing else None
        attendance, _ = Attendance.objects.update_or_create(
            session=session,
            player=player,
            defaults={
                "status": status,
                # « justifiée » n'a de sens que pour une absence ou une maladie
                "justified": entry.get("justified", False) and status in ("A", "M"),
                "note": entry.get("note", "")[:255],
                "marked_by": by,
            },
        )
        notify_attendance(attendance, previous)  # absent ou malade : la famille est prévenue
        saved += 1
    return saved
