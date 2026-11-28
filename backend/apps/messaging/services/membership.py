"""Ajouter et retirer des joueurs d'un groupe (§4.6.1 et §6.3).

Le coach tape un ID membre (M-…). Ce que devient la personne dépend de qui elle est :

| L'ID correspond à…                          | Résultat                                       |
|---------------------------------------------|------------------------------------------------|
| une demande de joueur en attente            | devient joueur de la catégorie du groupe       |
| un joueur de cette catégorie                | ajouté au groupe                               |
| un joueur d'une catégorie plus jeune        | ajouté en surclassement (sa catégorie reste)   |
| un joueur plus âgé, ou d'une autre section  | refusé                                         |
| un supporter sans demande                   | reçoit une proposition à accepter              |

`plan_addition` analyse sans rien modifier : elle sert à l'aperçu ET à l'ajout,
pour que les deux disent toujours la même chose.
"""

from dataclasses import dataclass

from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User
from apps.common.api.errors import ApiError
from apps.members.models import ParentLink, Player, PlayerRequest, PlayerSeason
from apps.members.services import accept_request

from ..models import Conversation, GroupInvitation, GroupPlayer, Participant


class Outcome:
    REGISTER = "register"  # demande en attente → devient joueur
    ADD = "add"  # joueur de la catégorie
    UPGRADE = "upgrade"  # joueur d'une catégorie plus jeune
    INVITE = "invite"  # supporter sans demande → proposition
    ALREADY_MEMBER = "already_member"
    ALREADY_INVITED = "already_invited"
    REFUSED_OLDER = "refused_older"
    REFUSED_SECTION = "refused_section"
    NOT_FOUND = "not_found"

    ALLOWED = {REGISTER, ADD, UPGRADE, INVITE}


MESSAGES = {
    Outcome.REGISTER: "Demande de joueur en attente : il deviendra joueur de cette catégorie.",
    Outcome.ADD: "Joueur de cette catégorie : il sera ajouté au groupe.",
    Outcome.UPGRADE: "Joueur d'une catégorie plus jeune : il sera ajouté en surclassement.",
    Outcome.INVITE: "Supporter sans demande de joueur : il recevra une proposition à accepter.",
    Outcome.ALREADY_MEMBER: "Déjà dans ce groupe.",
    Outcome.ALREADY_INVITED: "Une proposition lui a déjà été envoyée.",
    Outcome.REFUSED_OLDER: "Joueur d'une catégorie plus âgée : impossible de l'ajouter ici.",
    Outcome.REFUSED_SECTION: "Ce joueur n'est pas dans la section de ce groupe.",
    Outcome.NOT_FOUND: "Aucun compte ne correspond à cet ID.",
}


@dataclass
class Plan:
    outcome: str
    name: str = ""
    player: Player | None = None
    request: PlayerRequest | None = None
    user: User | None = None
    category_code: str | None = None

    @property
    def allowed(self) -> bool:
        return self.outcome in Outcome.ALLOWED

    @property
    def message(self) -> str:
        return MESSAGES[self.outcome]


def _normalize(code: str) -> str:
    code = (code or "").strip().upper().replace(" ", "")
    if code and not code.startswith("M-"):
        code = "M-" + code.removeprefix("M")
    return code


def _registration(player: Player, group: Conversation) -> PlayerSeason | None:
    return player.seasons.select_related("category").filter(season=group.season).first()


def _plan_for_player(player: Player, group: Conversation) -> Plan:
    plan = Plan(outcome=Outcome.ADD, name=f"{player.first_name} {player.last_name}", player=player)
    if player.section_id != group.section_id:
        plan.outcome = Outcome.REFUSED_SECTION
        return plan
    if group.group_players.filter(player=player, left_at__isnull=True).exists():
        plan.outcome = Outcome.ALREADY_MEMBER
        return plan
    registration = _registration(player, group)
    if registration is None or registration.status == PlayerSeason.Status.LEFT:
        # Ancien joueur qui revient : il s'inscrit dans la catégorie du groupe
        plan.outcome = Outcome.REGISTER
        return plan
    plan.category_code = registration.category.code
    if registration.category_id == group.category_id:
        plan.outcome = Outcome.ADD
    elif registration.category.order < group.category.order:
        plan.outcome = Outcome.UPGRADE
    else:
        plan.outcome = Outcome.REFUSED_OLDER
    return plan


def plan_addition(group: Conversation, code: str) -> Plan:
    code = _normalize(code)

    player = Player.objects.filter(member_code=code).first()
    if player:
        return _plan_for_player(player, group)

    request = PlayerRequest.objects.filter(code=code, status=PlayerRequest.Status.PENDING).first()
    if request:
        plan = Plan(
            Outcome.REGISTER, name=f"{request.first_name} {request.last_name}", request=request
        )
        if request.section_id != group.section_id:
            plan.outcome = Outcome.REFUSED_SECTION
        return plan

    user = User.objects.filter(member_code=code, status=User.Status.ACTIVE).first()
    if user:
        plan = Plan(Outcome.INVITE, name=user.get_full_name(), user=user)
        if group.invitations.filter(user=user, status=GroupInvitation.Status.PENDING).exists():
            plan.outcome = Outcome.ALREADY_INVITED
        return plan

    return Plan(Outcome.NOT_FOUND)


# --- Exécution ---------------------------------------------------------------------


def _enroll(group: Conversation, player: Player, *, upgraded: bool, by) -> GroupPlayer:
    """Ajoute le joueur et fait entrer dans le groupe le joueur (s'il a un compte)
    et ses parents approuvés."""
    membership = GroupPlayer.objects.create(
        conversation=group, player=player, is_upgraded=upgraded, added_by=by
    )
    if player.user_id:
        Participant.objects.get_or_create(
            conversation=group,
            user_id=player.user_id,
            player=player,
            left_at=None,
            defaults={"member_role": Participant.Role.PLAYER},
        )
    for link in ParentLink.objects.filter(player=player, status=ParentLink.Status.APPROVED):
        Participant.objects.get_or_create(
            conversation=group,
            user_id=link.parent_id,
            player=player,
            left_at=None,
            defaults={"member_role": Participant.Role.PARENT},
        )
    return membership


def _register(player: Player, group: Conversation, by) -> None:
    """Inscrit un joueur existant dans la catégorie du groupe pour la saison."""
    registration = _registration(player, group)
    if registration is None:
        PlayerSeason.objects.create(
            player=player,
            season=group.season,
            category=group.category,
            joined_at=timezone.localdate(),
            decided_by=by,
        )
    else:
        registration.category = group.category
        registration.status = PlayerSeason.Status.REGISTERED
        registration.left_at = None
        registration.save()


@transaction.atomic
def add_by_code(group: Conversation, code: str, *, by) -> Plan:
    plan = plan_addition(group, code)
    if not plan.allowed:
        raise ApiError(plan.outcome, plan.message)

    if plan.outcome == Outcome.INVITE:
        GroupInvitation.objects.create(conversation=group, user=plan.user, invited_by=by)
        return plan

    if plan.outcome == Outcome.REGISTER:
        if plan.request is not None:
            plan.player = accept_request(
                plan.request, category=group.category, decided_by=by, via="coach_group"
            )
        else:
            _register(plan.player, group, by)

    _enroll(group, plan.player, upgraded=plan.outcome == Outcome.UPGRADE, by=by)
    return plan


@transaction.atomic
def add_whole_category(group: Conversation, *, by) -> int:
    """Ajoute tous les joueurs inscrits dans la catégorie du groupe pour la saison."""
    already = group.group_players.filter(left_at__isnull=True).values_list("player_id", flat=True)
    registrations = (
        PlayerSeason.objects.filter(
            season=group.season, category=group.category, status=PlayerSeason.Status.REGISTERED
        )
        .exclude(player_id__in=already)
        .select_related("player")
    )
    count = 0
    for registration in registrations:
        _enroll(group, registration.player, upgraded=False, by=by)
        count += 1
    return count


@transaction.atomic
def remove_player(group: Conversation, player: Player, *, by) -> str:
    """Retire un joueur du groupe.

    - Groupe de SA catégorie : départ à confirmer par l'admin (PlayerSeason → exit_pending).
    - Groupe où il était surclassé : il sort simplement du groupe.
    Renvoie "exit_pending" ou "left_group".
    """
    membership = group.group_players.filter(player=player, left_at__isnull=True).first()
    if membership is None:
        raise ApiError("not_member", "Ce joueur n'est pas dans ce groupe.", status_code=404)

    now = timezone.now()
    membership.left_at = now
    membership.removed_by = by
    membership.save(update_fields=["left_at", "removed_by", "updated_at"])
    group.participants.filter(player=player, left_at__isnull=True).update(left_at=now)

    registration = _registration(player, group)
    if (
        not membership.is_upgraded
        and registration is not None
        and registration.category_id == group.category_id
        and registration.status == PlayerSeason.Status.REGISTERED
    ):
        registration.status = PlayerSeason.Status.EXIT_PENDING
        registration.save(update_fields=["status", "updated_at"])
        return "exit_pending"
    return "left_group"


# --- Propositions (supporter sans demande) ----------------------------------------


@transaction.atomic
def accept_invitation(invitation: GroupInvitation, user) -> Player:
    if invitation.user_id != user.pk or invitation.status != GroupInvitation.Status.PENDING:
        raise ApiError(
            "invalid_invitation", "Cette proposition n'est plus valable.", status_code=404
        )
    group = invitation.conversation
    if group.is_read_only:
        raise ApiError("invalid_invitation", "Ce groupe est archivé.")
    if user.birth_date is None:
        raise ApiError("birth_date_required", "Ajoute ta date de naissance à ton compte d'abord.")

    request = PlayerRequest.objects.filter(
        requested_by=user, for_self=True, status=PlayerRequest.Status.PENDING
    ).first()
    if request is None:
        request = PlayerRequest.objects.create(
            requested_by=user,
            for_self=True,
            first_name=user.first_name,
            last_name=user.last_name,
            birth_date=user.birth_date,
            section=group.section,
        )
    elif request.section_id != group.section_id:
        raise ApiError("refused_section", "Ta demande de joueur concerne une autre section.")

    player = accept_request(
        request, category=group.category, decided_by=invitation.invited_by, via="coach_group"
    )
    _enroll(group, player, upgraded=False, by=invitation.invited_by)
    invitation.status = GroupInvitation.Status.ACCEPTED
    invitation.decided_at = timezone.now()
    invitation.save(update_fields=["status", "decided_at", "updated_at"])
    return player


def decline_invitation(invitation: GroupInvitation, user) -> None:
    if invitation.user_id != user.pk or invitation.status != GroupInvitation.Status.PENDING:
        raise ApiError(
            "invalid_invitation", "Cette proposition n'est plus valable.", status_code=404
        )
    invitation.status = GroupInvitation.Status.DECLINED
    invitation.decided_at = timezone.now()
    invitation.save(update_fields=["status", "decided_at", "updated_at"])
