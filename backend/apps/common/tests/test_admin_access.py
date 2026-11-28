"""Qui peut entrer dans le back-office Django : uniquement l'équipe technique."""

import pytest
from django.urls import reverse

from apps.access.models import Assignment, Role
from apps.access.services import sync_access_catalog
from apps.accounts.models import User
from config.urls import admin_urlpatterns

PASSWORD = "Mahdia-2026!"


def can_open_admin(client, user) -> bool:
    client.force_login(user)
    response = client.get(reverse("admin:index"))
    return response.status_code == 200


@pytest.fixture
def make(db):
    def _make(first, last, **extra):
        return User.objects.create_user(
            first_name=first, last_name=last, password=PASSWORD, **extra
        )

    return _make


def test_supporter_is_refused(client, make):
    assert not can_open_admin(client, make("Hela", "Supporter"))


def test_club_admin_role_alone_is_refused(client, make):
    # Avoir le rôle « admin du club » ne donne pas accès au back-office Django :
    # l'équipe admin travaille depuis ses écrans dans l'app.
    sync_access_catalog()
    leila = make("Leila", "Haddad")
    Assignment.objects.create(user=leila, role=Role.objects.get(code="admin"))
    assert not can_open_admin(client, leila)


def test_suspended_technical_account_is_refused(client, make):
    account = make("Tech", "Suspendu", is_staff=True, status=User.Status.SUSPENDED)
    assert not can_open_admin(client, account)


def test_technical_account_is_accepted(client, make):
    assert can_open_admin(client, make("Tech", "Equipe", is_staff=True, is_superuser=True))


def test_login_page_refuses_supporter_credentials(client, make):
    supporter = make("Hela", "Supporter")
    response = client.post(
        reverse("admin:login"), {"username": supporter.username, "password": PASSWORD}
    )
    assert response.status_code == 200  # reste sur la page de connexion
    assert "_auth_user_id" not in client.session


def test_admin_can_be_turned_off():
    assert admin_urlpatterns(enabled=False, url="admin/") == []


def test_admin_url_can_be_changed():
    (pattern,) = admin_urlpatterns(enabled=True, url="/gestion-x7k2/")
    assert str(pattern.pattern) == "gestion-x7k2/"
