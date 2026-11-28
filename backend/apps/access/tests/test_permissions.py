"""Vérifier un droit selon le rôle et le périmètre (§5.5)."""

from datetime import timedelta

import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone

from apps.access.models import Assignment, AssignmentOverride, Feature, Permission, Role
from apps.access.services import has_perm, sync_access_catalog


@pytest.fixture
def catalog(db):
    sync_access_catalog()


@pytest.fixture
def coach_u13(catalog, make_user, season, u13):
    user = make_user("Karim", "Trabelsi")
    Assignment.objects.create(
        user=user, role=Role.objects.get(code="coach"), category=u13, season=season
    )
    return user


def test_catalog_sync_is_idempotent(catalog):
    assert sync_access_catalog() == {"features": 0, "permissions": 0, "roles": 0}
    assert Role.objects.filter(is_system=True).count() == 9


def test_sync_does_not_overwrite_admin_changes(catalog):
    coach = Role.objects.get(code="coach")
    coach.permissions.remove(Permission.objects.get(code="evaluations.write"))
    sync_access_catalog()
    assert not coach.permissions.filter(code="evaluations.write").exists()


def test_coach_has_rights_on_his_category_only(coach_u13, u13, u15, football):
    assert has_perm(coach_u13, "attendance.mark", category=u13)
    assert not has_perm(coach_u13, "attendance.mark", category=u15)
    assert not has_perm(coach_u13, "attendance.mark", section=football)  # toute la section
    assert not has_perm(coach_u13, "finance.view")


def test_supporter_without_role_has_no_rights(make_user, catalog, u13):
    assert not has_perm(make_user("Simple", "Supporter"), "attendance.mark", category=u13)


def test_section_role_covers_all_its_categories(catalog, make_user, football, u13, u15, handball):
    user = make_user("Responsable", "Foot")
    Assignment.objects.create(
        user=user, role=Role.objects.get(code="responsable"), section=football
    )
    assert has_perm(user, "players.requests.review", category=u13)
    assert has_perm(user, "players.requests.review", category=u15)
    assert not has_perm(user, "players.requests.review", section=handball)


def test_ended_assignment_removes_rights_immediately(coach_u13, u13):
    assignment = coach_u13.assignments.get()
    assignment.end(on=timezone.localdate() - timedelta(days=1))
    assert not has_perm(coach_u13, "attendance.mark", category=u13)


def test_override_can_remove_or_add_a_right(coach_u13, u13):
    assignment = coach_u13.assignments.get()
    AssignmentOverride.objects.create(
        assignment=assignment,
        permission=Permission.objects.get(code="attendance.mark"),
        granted=False,
    )
    AssignmentOverride.objects.create(
        assignment=assignment,
        permission=Permission.objects.get(code="evaluations.view"),
        granted=True,
    )
    assert not has_perm(coach_u13, "attendance.mark", category=u13)
    assert has_perm(coach_u13, "evaluations.view", category=u13)


def test_disabled_feature_gives_no_rights(coach_u13, u13):
    assert has_perm(coach_u13, "chat.manage_group", category=u13)
    Feature.objects.filter(code="chat").update(enabled=False)
    assert not has_perm(coach_u13, "chat.manage_group", category=u13)


def test_deactivated_role_gives_no_rights(coach_u13, u13):
    Role.objects.filter(code="coach").update(is_active=False)
    assert not has_perm(coach_u13, "attendance.mark", category=u13)


def test_assignment_in_closed_season_gives_no_rights(coach_u13, u13, season):
    season.status = season.Status.CLOSED
    season.save()
    assert not has_perm(coach_u13, "attendance.mark", category=u13)


def test_suspended_user_has_no_rights(coach_u13, u13):
    coach_u13.status = coach_u13.Status.SUSPENDED
    coach_u13.save()
    assert not has_perm(coach_u13, "attendance.mark", category=u13)


def test_scope_must_match_role(catalog, make_user, u13, football):
    user = make_user()
    with pytest.raises(ValidationError):
        Assignment.objects.create(user=user, role=Role.objects.get(code="coach"), section=football)
    with pytest.raises(ValidationError):
        Assignment.objects.create(user=user, role=Role.objects.get(code="admin"), category=u13)


def test_category_must_belong_to_section(catalog, make_user, u13, handball):
    with pytest.raises(ValidationError):
        Assignment.objects.create(
            user=make_user(), role=Role.objects.get(code="coach"), section=handball, category=u13
        )
