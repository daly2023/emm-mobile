"""Accepter ou refuser une demande de joueur (§6.3).

Accepter = le coach a ajouté le code dans son groupe (ou l'admin a décidé) :
  → Player créé (ID EMM-FB-0217), ou retrouvé s'il a déjà joué au club
  → PlayerSeason pour la saison en cours, dans la catégorie choisie (celle du coach)
  → pour un enfant : lien parent approuvé
Tout se fait d'un bloc : si une étape échoue, rien n'est enregistré.
"""

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.club.models import Season

from ..models import ParentLink, Player, PlayerRequest, PlayerSeason


@transaction.atomic
def accept_request(request: PlayerRequest, *, category, decided_by, via: str) -> Player:
    request = PlayerRequest.objects.select_for_update().get(pk=request.pk)
    if request.status != PlayerRequest.Status.PENDING:
        raise ValidationError("Cette demande a déjà été traitée.")
    if category.section_id != request.section_id:
        raise ValidationError("La catégorie n'est pas dans la section demandée.")
    season = Season.get_current()
    if season is None:
        raise ValidationError("Aucune saison en cours : crée ou active une saison d'abord.")

    player = _find_or_create_player(request)
    if PlayerSeason.objects.filter(player=player, season=season).exists():
        raise ValidationError("Ce joueur est déjà inscrit pour la saison en cours.")

    PlayerSeason.objects.create(
        player=player,
        season=season,
        category=category,
        joined_at=timezone.localdate(),
        decided_by=decided_by,
    )

    if not request.for_self:
        ParentLink.objects.update_or_create(
            parent=request.requested_by,
            player=player,
            defaults={
                "relation": request.relation,
                "status": ParentLink.Status.APPROVED,
                "reviewed_by": decided_by,
                "reviewed_at": timezone.now(),
            },
        )

    request.status = PlayerRequest.Status.ACCEPTED
    request.decided_by = decided_by
    request.decided_via = via
    request.decided_at = timezone.now()
    request.player = player
    request.save()
    return player


def _find_or_create_player(request: PlayerRequest) -> Player:
    # Un ancien joueur qui revient garde son ID et son historique.
    existing = Player.objects.filter(member_code=request.code).first()
    if request.for_self:
        existing = existing or Player.objects.filter(user=request.requested_by).first()
    if existing:
        return existing
    return Player.objects.create(
        first_name=request.first_name,
        last_name=request.last_name,
        birth_date=request.birth_date,
        section=request.section,
        user=request.requested_by if request.for_self else None,
        member_code=request.code,
    )


@transaction.atomic
def reject_request(request: PlayerRequest, *, decided_by, reason: str = "") -> PlayerRequest:
    request = PlayerRequest.objects.select_for_update().get(pk=request.pk)
    if request.status != PlayerRequest.Status.PENDING:
        raise ValidationError("Cette demande a déjà été traitée.")
    request.status = PlayerRequest.Status.REJECTED
    request.decided_by = decided_by
    request.decided_via = PlayerRequest.DecidedVia.ADMIN
    request.decided_at = timezone.now()
    request.reject_reason = reason
    request.save()
    return request
