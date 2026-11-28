"""Départs à confirmer par l'administration (§4.6.1).

Quand un coach retire un joueur du groupe de SA catégorie, son inscription passe en
« départ à confirmer ». L'admin vérifie (souvent en appelant le coach) puis :
- confirme : le joueur quitte le club pour la saison, sort de tous ses groupes et redevient
  supporter (son compte, son ID et son historique sont conservés) ;
- garde le joueur : il redevient inscrit et retourne dans le groupe d'où il a été retiré.
"""

from django.db import transaction
from django.utils import timezone

from apps.common.api.errors import ApiError

from ..models import PlayerSeason


def _pending(registration: PlayerSeason) -> PlayerSeason:
    registration = PlayerSeason.objects.select_for_update().get(pk=registration.pk)
    if registration.status != PlayerSeason.Status.EXIT_PENDING:
        raise ApiError("not_pending", "Ce départ a déjà été traité.")
    return registration


@transaction.atomic
def confirm_exit(registration: PlayerSeason, *, by, reason: str = "") -> PlayerSeason:
    from apps.messaging.models import GroupPlayer, Participant

    registration = _pending(registration)
    now = timezone.now()
    registration.status = PlayerSeason.Status.LEFT
    registration.left_at = timezone.localdate()
    registration.left_reason = reason[:255]
    registration.decided_by = by
    registration.save()

    # Il sort de tous les groupes de la saison (y compris ceux où il était surclassé)
    player = registration.player
    season = registration.season
    GroupPlayer.objects.filter(
        player=player, conversation__season=season, left_at__isnull=True
    ).update(left_at=now, removed_by=by)
    Participant.objects.filter(
        player=player, conversation__season=season, left_at__isnull=True
    ).update(left_at=now)
    return registration


@transaction.atomic
def restore_player(registration: PlayerSeason, *, by) -> PlayerSeason:
    from apps.messaging.models import GroupPlayer
    from apps.messaging.services.membership import enroll

    registration = _pending(registration)
    registration.status = PlayerSeason.Status.REGISTERED
    registration.decided_by = by
    registration.save()

    # Retour dans le dernier groupe de sa catégorie d'où il a été retiré
    last_removal = (
        GroupPlayer.objects.filter(
            player=registration.player,
            conversation__season=registration.season,
            conversation__category=registration.category,
            left_at__isnull=False,
        )
        .select_related("conversation")
        .order_by("-left_at")
        .first()
    )
    if (
        last_removal
        and not last_removal.conversation.group_players.filter(
            player=registration.player, left_at__isnull=True
        ).exists()
    ):
        enroll(last_removal.conversation, registration.player, upgraded=False, by=by)
    return registration
