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
