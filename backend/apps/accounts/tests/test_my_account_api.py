"""Mon compte : e-mail, téléphone, vérification, mot de passe, appareils, suppression."""

import re
from datetime import date

import pytest
from django.core import mail
from rest_framework.test import APIClient

from apps.accounts.models import Device, User
from apps.members.models import Player, PlayerRequest

PASSWORD = "Mahdia-2026!"
DEVICE = {"platform": "web", "name": "Chrome"}


@pytest.fixture
def api():
    return APIClient()


def register(api, **overrides):
    data = {
        "first_name": "Ahmed",
        "last_name": "Ben Salem",
        "birth_date": "1998-03-14",
        "gender": "M",
        "password": PASSWORD,
        "accept_terms": True,
        "device": DEVICE,
        **overrides,
    }
    response = api.post("/api/v1/auth/register/", data, format="json")
    assert response.status_code == 201, response.json()
    return response.json()["tokens"]


def login(api, identifier="ahmed.bensalem", password=PASSWORD):
    return api.post(
        "/api/v1/auth/login/",
        {"identifier": identifier, "password": password, "device": DEVICE},
        format="json",
    )


@pytest.fixture
def me(api, db):
    """Client connecté (compte sans e-mail ni téléphone)."""
    tokens = register(api)
    api.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
    return tokens


def code_from_last_email() -> str:
    return re.search(r"\b(\d{6})\b", mail.outbox[-1].body).group(1)


# --- E-mail et téléphone -------------------------------------------------------------


def test_add_email_and_phone(api, me):
    response = api.patch(
        "/api/v1/me/", {"email": " Ahmed@Mail.TN ", "phone": "22 123 456"}, format="json"
    )
    assert response.status_code == 200
    body = response.json()
    assert body["email"] == "ahmed@mail.tn" and body["is_email_verified"] is False
    assert body["phone"] == "+21622123456"


def test_patch_without_a_field_does_not_erase_it(api, me):
    api.patch("/api/v1/me/", {"email": "ahmed@mail.tn", "phone": "22123456"}, format="json")
    response = api.patch("/api/v1/me/", {"phone": "98765432"}, format="json")
    assert response.json()["email"] == "ahmed@mail.tn"  # toujours là
    assert response.json()["phone"] == "+21698765432"


def test_email_can_be_removed(api, me):
    api.patch("/api/v1/me/", {"email": "ahmed@mail.tn"}, format="json")
    assert api.patch("/api/v1/me/", {"email": ""}, format="json").json()["email"] is None


def test_email_already_used_by_someone_else(api, me):
    User.objects.create_user(first_name="Sonia", last_name="Kefi", email="pris@mail.tn")
    response = api.patch("/api/v1/me/", {"email": "PRIS@mail.tn"}, format="json")
    assert response.status_code == 400
    assert "email" in response.json()["fields"]


def test_phone_written_differently_is_still_a_duplicate(api, me):
    User.objects.create_user(first_name="Sonia", last_name="Kefi", phone="22 123 456")
    response = api.patch("/api/v1/me/", {"phone": "+216 22 123 456"}, format="json")
    assert response.status_code == 400
    assert "phone" in response.json()["fields"]


def test_names_cannot_be_changed_here(api, me):
    api.patch("/api/v1/me/", {"first_name": "Pseudo"}, format="json")
    assert User.objects.get().first_name == "Ahmed"


def test_changing_email_makes_it_unverified_again(api, me):
    api.patch("/api/v1/me/", {"email": "ahmed@mail.tn"}, format="json")
    User.objects.update(is_email_verified=True)
    body = api.patch("/api/v1/me/", {"email": "nouveau@mail.tn"}, format="json").json()
    assert body["is_email_verified"] is False


# --- Vérification de l'e-mail -----------------------------------------------------


def test_verify_email_with_a_code(api, me):
    api.patch("/api/v1/me/", {"email": "ahmed@mail.tn"}, format="json")
    assert api.post("/api/v1/me/email/send-code/").status_code == 200
    assert mail.outbox[-1].to == ["ahmed@mail.tn"]
    response = api.post("/api/v1/me/email/verify/", {"code": code_from_last_email()}, format="json")
    assert response.status_code == 200
    assert response.json()["is_email_verified"] is True
    # Désormais on peut se connecter avec son e-mail
    assert login(api, "ahmed@mail.tn").status_code == 200


def test_send_code_without_email(api, me):
    response = api.post("/api/v1/me/email/send-code/")
    assert response.status_code == 400
    assert response.json()["code"] == "no_email"


def test_wrong_verification_code(api, me):
    api.patch("/api/v1/me/", {"email": "ahmed@mail.tn"}, format="json")
    api.post("/api/v1/me/email/send-code/")
    wrong = "000000" if code_from_last_email() != "000000" else "111111"
    response = api.post("/api/v1/me/email/verify/", {"code": wrong}, format="json")
    assert response.json()["code"] == "invalid_code"
    assert User.objects.get().is_email_verified is False


# --- Mot de passe et appareils -----------------------------------------------------


def test_change_password_keeps_this_device_and_disconnects_others(api, me):
    other = login(api).json()["tokens"]
    response = api.post(
        "/api/v1/me/password/",
        {"current_password": PASSWORD, "new_password": "Makarem-Or-1937"},
        format="json",
    )
    assert response.status_code == 200
    assert api.get("/api/v1/me/").status_code == 200  # cet appareil reste connecté
    api.credentials(HTTP_AUTHORIZATION=f"Bearer {other['access']}")
    assert api.get("/api/v1/me/").status_code == 401  # l'autre est coupé
    assert login(api, password="Makarem-Or-1937").status_code == 200


def test_change_password_needs_the_current_one(api, me):
    response = api.post(
        "/api/v1/me/password/",
        {"current_password": "mauvais", "new_password": "Makarem-Or-1937"},
        format="json",
    )
    assert response.status_code == 400
    assert "current_password" in response.json()["fields"]


def test_change_password_refuses_a_weak_one(api, me):
    response = api.post(
        "/api/v1/me/password/",
        {"current_password": PASSWORD, "new_password": "12345678"},
        format="json",
    )
    assert "new_password" in response.json()["fields"]


def test_revoke_all_other_devices(api, me):
    login(api)
    login(api)
    response = api.post("/api/v1/me/devices/revoke-others/")
    assert response.status_code == 200
    assert Device.objects.filter(revoked_at__isnull=True).count() == 1
    assert api.get("/api/v1/me/").status_code == 200


# --- Suppression du compte ---------------------------------------------------------


def test_delete_account_anonymizes_everything(api, me):
    api.patch("/api/v1/me/", {"email": "ahmed@mail.tn", "phone": "22123456"}, format="json")
    response = api.post("/api/v1/me/delete/", {"password": PASSWORD}, format="json")
    assert response.status_code == 204

    user = User.objects.get()
    assert user.status == User.Status.DELETED
    assert (user.first_name, user.last_name) == ("Compte", "Supprimé")
    assert user.email is None and user.phone is None and user.birth_date is None
    assert user.username.startswith("supprime.")
    assert not user.has_usable_password()
    assert api.get("/api/v1/me/").status_code == 401
    assert login(api).status_code == 401
    # L'e-mail et le téléphone sont libérés pour un nouveau compte
    register(api, first_name="Nouveau", email="ahmed@mail.tn", phone="22123456")


def test_delete_account_needs_the_password(api, me):
    response = api.post("/api/v1/me/delete/", {"password": "mauvais"}, format="json")
    assert response.status_code == 400
    assert User.objects.get().status == User.Status.ACTIVE


def test_delete_account_keeps_club_history(api, football, db):
    tokens = register(api, is_player=True, player_section="FB")
    user = User.objects.get()
    player = Player.objects.create(
        first_name="Ahmed",
        last_name="Ben Salem",
        birth_date=date(1998, 3, 14),
        section=football,
        user=user,
        member_code=user.member_code,
    )
    api.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
    api.post("/api/v1/me/delete/", {"password": PASSWORD}, format="json")

    player.refresh_from_db()
    assert player.user is None  # la fiche joueur reste, sans lien vers la personne
    assert PlayerRequest.objects.get().status == "cancelled"
