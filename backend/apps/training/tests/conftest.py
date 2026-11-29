"""Données communes aux tests des séances : un coach U13 et son groupe."""

import pytest

from apps.access.models import Assignment, Role
from apps.access.services import sync_access_catalog
from apps.messaging.services.groups import create_group


@pytest.fixture
def catalog(db):
    sync_access_catalog()


@pytest.fixture
def coach(make_user, catalog, season, u13):
    user = make_user("Karim", "Trabelsi")
    Assignment.objects.create(
        user=user, role=Role.objects.get(code="coach"), category=u13, season=season
    )
    return user


@pytest.fixture
def group(coach, u13):
    return create_group(coach, category=u13)
