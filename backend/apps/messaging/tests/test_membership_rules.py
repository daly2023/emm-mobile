"""Les règles de l'ajout par ID dans le groupe du coach (§4.6.1 et §6.3)."""

from datetime import date

import pytest

from apps.access.models import Assignment
from apps.club.models import Category
from apps.common.api.errors import ApiError
from apps.members.models import ParentLink, Player, PlayerRequest, PlayerSeason
from apps.messaging.models import GroupInvitation, Participant
from apps.messaging.services import membership
from apps.messaging.services.access import can_manage, visible_groups
from apps.messaging.services.membership import Outcome


def test_group_belongs_to_category_and_season(group, u13, season):
    assert group.category == u13 and group.season == season
    assert group.title == "Minimes U13 · 2026-27"


def test_pending_request_becomes_player_of_the_group_category(group, coach, pending_request, u13):
    request = pending_request()
    plan = membership.plan_addition(group, request.code)
    assert plan.outcome == Outcome.REGISTER and plan.name == "Ahmed Ben Ali"

    membership.add_by_code(group, request.code, by=coach)

    player = Player.objects.get(user=request.requested_by)
    assert player.player_id == "EMM-FB-0001"
    assert PlayerSeason.objects.get(player=player).category == u13
    assert group.group_players.filter(player=player, left_at__isnull=True).exists()
    assert group.participants.filter(user=request.requested_by, member_role="player").exists()


def test_code_can_be_typed_loosely(group, pending_request):
    request = pending_request()
    digits = request.code.removeprefix("M-")
    assert membership.plan_addition(group, f" m-{digits} ").outcome == Outcome.REGISTER
    assert membership.plan_addition(group, digits).outcome == Outcome.REGISTER


def test_child_request_brings_the_parent_into_the_group(group, coach, make_user, football):
    parent = make_user("Mohamed", "Gharbi")
    request = PlayerRequest.objects.create(
        requested_by=parent,
        for_self=False,
        first_name="Amine",
        last_name="Gharbi",
        birth_date=date(2014, 9, 4),
        section=football,
        relation="pere",
    )
    membership.add_by_code(group, request.code, by=coach)
    child = Player.objects.get(member_code=request.code)
    assert child.user is None
    participant = group.participants.get(user=parent)
    assert participant.member_role == Participant.Role.PARENT and participant.player == child


def test_player_of_the_same_category_is_added(group, coach, registered_player, u13):
    player = registered_player(u13)
    assert membership.plan_addition(group, player.member_code).outcome == Outcome.ADD
    membership.add_by_code(group, player.member_code, by=coach)
    assert not group.group_players.get(player=player).is_upgraded


def test_younger_player_is_added_as_upgraded_and_keeps_his_category(
    group, coach, registered_player, u11
):
    player = registered_player(u11)
    assert membership.plan_addition(group, player.member_code).outcome == Outcome.UPGRADE
    membership.add_by_code(group, player.member_code, by=coach)
    assert group.group_players.get(player=player).is_upgraded
    assert PlayerSeason.objects.get(player=player).category == u11  # catégorie inchangée


def test_older_player_is_refused(group, coach, registered_player, u15):
    player = registered_player(u15)
    assert membership.plan_addition(group, player.member_code).outcome == Outcome.REFUSED_OLDER
    with pytest.raises(ApiError):
        membership.add_by_code(group, player.member_code, by=coach)


def test_other_section_is_refused(group, pending_request, handball):
    request = pending_request(section=handball)
    assert membership.plan_addition(group, request.code).outcome == Outcome.REFUSED_SECTION


def test_supporter_without_request_gets_a_proposal(group, coach, make_user):
    supporter = make_user("Sami", "Sansdemande", birth_date=date(2014, 5, 5))
    assert membership.plan_addition(group, supporter.member_code).outcome == Outcome.INVITE
    membership.add_by_code(group, supporter.member_code, by=coach)
    invitation = GroupInvitation.objects.get(user=supporter)
    assert invitation.status == "pending"
    assert not Player.objects.filter(user=supporter).exists()  # pas joueur sans son accord
    assert membership.plan_addition(group, supporter.member_code).outcome == Outcome.ALREADY_INVITED


def test_accepting_the_proposal_makes_him_a_player(group, coach, make_user, u13):
    supporter = make_user("Sami", "Sansdemande", birth_date=date(2014, 5, 5))
    membership.add_by_code(group, supporter.member_code, by=coach)
    invitation = GroupInvitation.objects.get(user=supporter)
    player = membership.accept_invitation(invitation, supporter)
    assert PlayerSeason.objects.get(player=player).category == u13
    assert group.group_players.filter(player=player).exists()
    invitation.refresh_from_db()
    assert invitation.status == "accepted"


def test_declining_the_proposal_changes_nothing(group, coach, make_user):
    supporter = make_user("Sami", "Sansdemande", birth_date=date(2014, 5, 5))
    membership.add_by_code(group, supporter.member_code, by=coach)
    membership.decline_invitation(GroupInvitation.objects.get(user=supporter), supporter)
    assert not Player.objects.filter(user=supporter).exists()


def test_someone_else_cannot_accept_the_proposal(group, coach, make_user):
    supporter = make_user("Sami", "Sansdemande", birth_date=date(2014, 5, 5))
    membership.add_by_code(group, supporter.member_code, by=coach)
    with pytest.raises(ApiError):
        membership.accept_invitation(
            GroupInvitation.objects.get(user=supporter), make_user("Autre", "Personne")
        )


def test_unknown_code_and_already_member(group, coach, registered_player, u13):
    assert membership.plan_addition(group, "M-999999").outcome == Outcome.NOT_FOUND
    player = registered_player(u13)
    membership.add_by_code(group, player.member_code, by=coach)
    assert membership.plan_addition(group, player.member_code).outcome == Outcome.ALREADY_MEMBER


def test_whole_category_adds_every_registered_player(group, coach, registered_player, u13, u11):
    registered_player(u13, "Ali", "Un")
    registered_player(u13, "Ali", "Deux")
    registered_player(u11, "Petit", "Frere")  # autre catégorie : pas ajouté
    assert membership.add_whole_category(group, by=coach) == 2
    assert membership.add_whole_category(group, by=coach) == 0  # pas de doublon


def test_approved_parents_join_with_the_player(group, coach, registered_player, make_user, u13):
    player = registered_player(u13)
    parent = make_user("Amira", "Jlassi")
    ParentLink.objects.create(parent=parent, player=player, relation="mere", status="approved")
    membership.add_by_code(group, player.member_code, by=coach)
    assert group.participants.filter(user=parent, member_role="parent").exists()


# --- Retrait ------------------------------------------------------------------------


def test_removing_from_own_category_group_needs_admin_confirmation(
    group, coach, registered_player, u13
):
    player = registered_player(u13)
    membership.add_by_code(group, player.member_code, by=coach)
    assert membership.remove_player(group, player, by=coach) == "exit_pending"
    assert PlayerSeason.objects.get(player=player).status == PlayerSeason.Status.EXIT_PENDING
    assert not group.group_players.filter(player=player, left_at__isnull=True).exists()


def test_removing_an_upgraded_player_just_leaves_the_group(group, coach, registered_player, u11):
    player = registered_player(u11)
    membership.add_by_code(group, player.member_code, by=coach)
    assert membership.remove_player(group, player, by=coach) == "left_group"
    assert PlayerSeason.objects.get(player=player).status == PlayerSeason.Status.REGISTERED


def test_removed_player_and_parents_stop_seeing_the_group(
    group, coach, registered_player, make_user, u13
):
    user = make_user("Youssef", "Jlassi")
    player = registered_player(u13, user=user)
    membership.add_by_code(group, player.member_code, by=coach)
    assert visible_groups(user).filter(pk=group.pk).exists()
    membership.remove_player(group, player, by=coach)
    assert not visible_groups(user).filter(pk=group.pk).exists()


# --- Le coach qui part ---------------------------------------------------------------


def test_rights_come_from_the_role_not_the_person(group, coach, make_user, season, u13):
    from apps.access.models import Role

    assert can_manage(coach, group)
    Assignment.objects.get(user=coach).end(on=date(2020, 1, 1))  # le coach part
    assert not can_manage(coach, group)
    assert not visible_groups(coach).filter(pk=group.pk).exists()

    successor = make_user("Nouveau", "Coach")
    Assignment.objects.create(
        user=successor, role=Role.objects.get(code="coach"), category=u13, season=season
    )
    assert can_manage(successor, group)  # il récupère le groupe tel quel


def test_coach_cannot_manage_another_category(coach, football, season):
    u15 = Category.objects.get_or_create(
        section=football,
        code="U15",
        defaults={"name_fr": "Cadets", "order": 3, "age_min": 14, "age_max": 15},
    )[0]
    from apps.messaging.services.groups import create_group

    with pytest.raises(ApiError):
        create_group(coach, category=u15)
