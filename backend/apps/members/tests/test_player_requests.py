"""Devenir joueur : demande, acceptation par le coach, inscription par saison (§6.2, §6.3)."""

from datetime import date

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError

from apps.members.models import ParentLink, Player, PlayerRequest, PlayerSeason
from apps.members.services import accept_request, reject_request


@pytest.fixture
def coach(make_user):
    return make_user("Karim", "Trabelsi")


def self_request(user, section, birth=date(2014, 4, 2)):
    return PlayerRequest.objects.create(
        requested_by=user,
        for_self=True,
        first_name=user.first_name,
        last_name=user.last_name,
        birth_date=birth,
        section=section,
    )


def child_request(parent, section, first="Youssef", last="Ben Ali"):
    return PlayerRequest.objects.create(
        requested_by=parent,
        for_self=False,
        first_name=first,
        last_name=last,
        birth_date=date(2017, 9, 1),
        section=section,
        relation="pere",
    )


def test_self_request_uses_the_account_code(make_user, football):
    user = make_user()
    request = self_request(user, football)
    assert request.code == user.member_code


def test_child_request_gets_its_own_code(make_user, football):
    parent = make_user()
    request = child_request(parent, football)
    assert request.code.startswith("M-")
    assert request.code != parent.member_code


def test_child_request_needs_relation(make_user, football):
    with pytest.raises(ValidationError):
        PlayerRequest.objects.create(
            requested_by=make_user(),
            for_self=False,
            first_name="Youssef",
            last_name="Ben Ali",
            birth_date=date(2017, 9, 1),
            section=football,
        )


def test_only_one_pending_self_request(make_user, football):
    user = make_user()
    self_request(user, football)
    with pytest.raises(IntegrityError):
        self_request(user, football)


def test_accepting_creates_player_and_season_registration(make_user, coach, season, football, u13):
    user = make_user()
    player = accept_request(
        self_request(user, football), category=u13, decided_by=coach, via="coach_group"
    )

    assert player.player_id == "EMM-FB-0001"
    assert player.user == user
    registration = PlayerSeason.objects.get(player=player)
    assert (registration.season, registration.category) == (season, u13)
    request = PlayerRequest.objects.get(player=player)
    assert (request.status, request.decided_via) == ("accepted", "coach_group")


def test_player_ids_follow_each_other_per_section(
    make_user, coach, season, football, handball, u13
):
    from apps.club.models import Category

    hb_u13 = Category.objects.create(
        section=handball, code="U13", name_fr="Minimes", order=2, age_min=12, age_max=13
    )
    p1 = accept_request(
        self_request(make_user("Ali", "Un"), football),
        category=u13,
        decided_by=coach,
        via="coach_group",
    )
    p2 = accept_request(
        self_request(make_user("Ali", "Deux"), football),
        category=u13,
        decided_by=coach,
        via="coach_group",
    )
    p3 = accept_request(
        self_request(make_user("Ali", "Trois"), handball),
        category=hb_u13,
        decided_by=coach,
        via="coach_group",
    )
    assert [p1.player_id, p2.player_id, p3.player_id] == [
        "EMM-FB-0001",
        "EMM-FB-0002",
        "EMM-HB-0001",
    ]


def test_accepting_child_creates_approved_parent_link(make_user, coach, season, football, u11):
    parent = make_user()
    request = child_request(parent, football)
    player = accept_request(request, category=u11, decided_by=coach, via="coach_group")

    assert player.user is None  # pas de compte pour l'enfant
    assert player.member_code == request.code
    link = ParentLink.objects.get(parent=parent, player=player)
    assert link.status == ParentLink.Status.APPROVED


def test_parent_can_have_several_children(make_user, coach, season, football, u11):
    parent = make_user()
    accept_request(
        child_request(parent, football, "Youssef"),
        category=u11,
        decided_by=coach,
        via="coach_group",
    )
    accept_request(
        child_request(parent, football, "Amine"), category=u11, decided_by=coach, via="coach_group"
    )
    assert parent.children_links.count() == 2


def test_request_cannot_be_accepted_twice(make_user, coach, season, football, u13):
    request = self_request(make_user(), football)
    accept_request(request, category=u13, decided_by=coach, via="coach_group")
    with pytest.raises(ValidationError):
        accept_request(request, category=u13, decided_by=coach, via="coach_group")


def test_category_must_be_in_requested_section(make_user, coach, season, handball, u13):
    with pytest.raises(ValidationError):
        accept_request(
            self_request(make_user(), handball), category=u13, decided_by=coach, via="coach_group"
        )


def test_no_current_season_means_no_acceptance(make_user, coach, football, u13):
    with pytest.raises(ValidationError):
        accept_request(
            self_request(make_user(), football), category=u13, decided_by=coach, via="coach_group"
        )
    assert not Player.objects.exists()  # rien n'a été enregistré


def test_rejected_request(make_user, coach, football):
    request = reject_request(
        self_request(make_user(), football), decided_by=coach, reason="Inconnu du coach"
    )
    assert request.status == "rejected"
    assert not Player.objects.exists()
