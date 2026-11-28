"""Chaque page de l'administration s'ouvre sans erreur (liste et formulaire d'ajout)."""

import pytest
from django.contrib import admin
from django.urls import reverse

from apps.accounts.models import User


@pytest.fixture
def admin_client(client, db):
    superuser = User.objects.create_superuser(
        first_name="Admin", last_name="Technique", password="Mahdia-2026!"
    )
    client.force_login(superuser)
    return client


REGISTERED = [(model._meta.app_label, model._meta.model_name) for model in admin.site._registry]


@pytest.mark.parametrize("app_label, model_name", REGISTERED)
def test_admin_list_page_opens(admin_client, app_label, model_name):
    response = admin_client.get(reverse(f"admin:{app_label}_{model_name}_changelist"))
    assert response.status_code == 200


@pytest.mark.parametrize("app_label, model_name", REGISTERED)
def test_admin_add_page_opens_or_is_disabled(admin_client, app_label, model_name):
    response = admin_client.get(reverse(f"admin:{app_label}_{model_name}_add"))
    assert response.status_code in (200, 403)


def test_admin_creates_user_with_real_name_only(admin_client):
    response = admin_client.post(
        reverse("admin:accounts_user_add"),
        {
            "first_name": "sami",
            "last_name": "BEN SALAH",
            "password1": "Mahdia-2026!",
            "password2": "Mahdia-2026!",
        },
    )
    assert response.status_code == 302, response.content[:2000]
    user = User.objects.get(last_name="Ben Salah")
    assert user.username == "sami.bensalah"
    assert user.member_code.startswith("M-")


def _add_user(admin_client, first, last, **extra):
    data = {
        "first_name": first,
        "last_name": last,
        "password1": "Mahdia-2026!",
        "password2": "Mahdia-2026!",
        **extra,
    }
    return admin_client.post(reverse("admin:accounts_user_add"), data)


def test_admin_add_page_has_email_and_phone(admin_client):
    html = admin_client.get(reverse("admin:accounts_user_add")).content.decode()
    assert 'name="phone"' in html
    assert 'name="email"' in html
    assert "indispensable pour récupérer le compte" in html


def test_admin_creates_user_with_phone(admin_client):
    response = _add_user(admin_client, "Rania", "Kefi", phone="22 123 456")
    assert response.status_code == 302
    assert User.objects.get(last_name="Kefi").phone == "+21622123456"


def test_admin_refuses_duplicate_phone_with_a_message(admin_client):
    _add_user(admin_client, "Rania", "Kefi", phone="22 123 456")
    # Même numéro écrit autrement : refusé avec un message, sans plantage
    response = _add_user(admin_client, "Sonia", "Kefi", phone="+216 22 123 456")
    assert response.status_code == 200
    assert not User.objects.filter(first_name="Sonia").exists()


def test_admin_refuses_fake_name_with_a_message(admin_client):
    response = _add_user(admin_client, "Makarem1928", "Fan")
    assert response.status_code == 200
    assert "vrai nom" in response.content.decode()


def test_roles_cannot_be_bulk_deleted(admin_client):
    from apps.access.services import sync_access_catalog

    sync_access_catalog()
    html = admin_client.get(reverse("admin:access_role_changelist")).content.decode()
    assert "delete_selected" not in html
