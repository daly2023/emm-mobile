"""API d'authentification : inscription, connexion, tokens, appareils (écrans 03, 32, 33)."""

import pytest
from rest_framework.test import APIClient

from apps.accounts.models import Device, LoginAttempt, User
from apps.members.models import PlayerRequest

PASSWORD = "Mahdia-2026!"
DEVICE = {"platform": "web", "name": "Chrome"}


@pytest.fixture
def api():
    return APIClient()


def register(api, **overrides):
    data = {
        "first_name": "ahmed",
        "last_name": "BEN SALEM",
        "birth_date": "1998-03-14",
        "gender": "M",
        "password": PASSWORD,
        "accept_terms": True,
        "device": DEVICE,
        **overrides,
    }
    return api.post("/api/v1/auth/register/", data, format="json")


def login(api, identifier, password=PASSWORD):
    return api.post(
        "/api/v1/auth/login/",
        {"identifier": identifier, "password": password, "device": DEVICE},
        format="json",
    )


def auth(api, access):
    api.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")


# --- Inscription ----------------------------------------------------------------


def test_register_returns_generated_identifiers_and_tokens(api, db):
    response = register(api)
    assert response.status_code == 201, response.json()
    body = response.json()
    assert body["user"]["username"] == "ahmed.bensalem"
    assert body["user"]["first_name"] == "Ahmed"
    assert body["user"]["member_code"].startswith("M-")
    assert body["user"]["email"] is None and body["user"]["phone"] is None
    assert body["tokens"]["access"] and body["tokens"]["refresh"]
    assert Device.objects.get().platform == "web"


def test_register_with_optional_email_and_phone(api, db):
    response = register(api, email=" Ahmed@Mail.TN ", phone="22 123 456")
    assert response.status_code == 201
    assert response.json()["user"]["email"] == "ahmed@mail.tn"
    assert response.json()["user"]["phone"] == "+21622123456"


def test_register_refuses_fake_name_with_field_error(api, db):
    response = register(api, first_name="Makarem1928")
    assert response.status_code == 400
    body = response.json()
    assert body["code"] == "invalid"
    assert "first_name" in body["fields"]
    assert "vrai nom" in body["message"]


def test_register_refuses_duplicate_phone_written_differently(api, db):
    register(api, phone="22 123 456")
    response = register(api, first_name="Sonia", phone="+216 22 123 456")
    assert response.status_code == 400
    assert "phone" in response.json()["fields"]


def test_register_refuses_weak_password(api, db):
    response = register(api, password="12345678")
    assert response.status_code == 400
    assert "password" in response.json()["fields"]


def test_register_requires_terms(api, db):
    response = register(api, accept_terms=False)
    assert response.status_code == 400
    assert "accept_terms" in response.json()["fields"]


def test_register_as_player_creates_pending_request(api, football):
    response = register(api, is_player=True, player_section="FB")
    assert response.status_code == 201
    assert response.json()["user"]["player_request_status"] == "pending"
    request = PlayerRequest.objects.get()
    assert request.for_self and request.section == football
    assert request.code == response.json()["user"]["member_code"]


def test_register_as_player_needs_a_section(api, db):
    response = register(api, is_player=True)
    assert response.status_code == 400
    assert "player_section" in response.json()["fields"]
    assert not User.objects.exists()  # rien n'est créé


# --- Connexion ------------------------------------------------------------------


def test_login_with_generated_username(api, db):
    register(api)
    response = login(api, "Ahmed.BenSalem")  # majuscules acceptées
    assert response.status_code == 200
    assert response.json()["user"]["username"] == "ahmed.bensalem"


def test_login_with_phone(api, db):
    register(api, phone="22 123 456")
    assert login(api, "22123456").status_code == 200


def test_login_with_unverified_email_is_refused(api, db):
    register(api, email="ahmed@mail.tn")
    assert login(api, "ahmed@mail.tn").status_code == 401
    User.objects.update(is_email_verified=True)
    assert login(api, "ahmed@mail.tn").status_code == 200


def test_wrong_password_gives_a_generic_message(api, db):
    register(api)
    response = login(api, "ahmed.bensalem", "mauvais")
    assert response.status_code == 401
    assert response.json() == {
        "code": "invalid_credentials",
        "message": "Identifiant ou mot de passe incorrect.",
        "fields": {},
    }
    assert login(api, "inconnu").json()["code"] == "invalid_credentials"


def test_login_is_locked_after_five_failures(api, db):
    register(api)
    for _ in range(5):
        login(api, "ahmed.bensalem", "mauvais")
    response = login(api, "ahmed.bensalem")  # même avec le bon mot de passe
    assert response.status_code == 429
    assert response.json()["code"] == "account_locked"


def test_failures_count_again_after_a_success(api, db):
    register(api)
    for _ in range(4):
        login(api, "ahmed.bensalem", "mauvais")
    assert login(api, "ahmed.bensalem").status_code == 200
    login(api, "ahmed.bensalem", "mauvais")
    assert login(api, "ahmed.bensalem").status_code == 200
    assert LoginAttempt.objects.filter(success=False).count() == 5


def test_suspended_account_cannot_login(api, db):
    register(api)
    User.objects.update(status=User.Status.SUSPENDED)
    assert login(api, "ahmed.bensalem").json()["code"] == "account_suspended"


# --- Tokens, profil, appareils -----------------------------------------------------


def test_me_requires_a_token(api, db):
    assert api.get("/api/v1/me/").status_code == 401


def test_me_returns_profile(api, db):
    tokens = register(api).json()["tokens"]
    auth(api, tokens["access"])
    response = api.get("/api/v1/me/")
    assert response.status_code == 200
    assert response.json()["username"] == "ahmed.bensalem"


def test_refresh_rotates_and_old_refresh_stops_working(api, db):
    tokens = register(api).json()["tokens"]
    response = api.post("/api/v1/auth/refresh/", {"refresh": tokens["refresh"]}, format="json")
    assert response.status_code == 200
    new = response.json()
    assert new["refresh"] != tokens["refresh"]
    auth(api, new["access"])
    assert api.get("/api/v1/me/").status_code == 200


def test_reusing_an_old_refresh_disconnects_the_device(api, db):
    tokens = register(api).json()["tokens"]
    new = api.post("/api/v1/auth/refresh/", {"refresh": tokens["refresh"]}, format="json").json()
    # Quelqu'un réutilise l'ancien refresh (vol probable)
    stolen = api.post("/api/v1/auth/refresh/", {"refresh": tokens["refresh"]}, format="json")
    assert stolen.status_code == 401
    # Par sécurité, même les tokens les plus récents de cet appareil ne marchent plus
    assert (
        api.post("/api/v1/auth/refresh/", {"refresh": new["refresh"]}, format="json").status_code
        == 401
    )
    auth(api, new["access"])
    assert api.get("/api/v1/me/").status_code == 401


def test_logout_closes_this_device(api, db):
    tokens = register(api).json()["tokens"]
    assert (
        api.post("/api/v1/auth/logout/", {"refresh": tokens["refresh"]}, format="json").status_code
        == 204
    )
    auth(api, tokens["access"])
    assert api.get("/api/v1/me/").status_code == 401
    refresh = api.post("/api/v1/auth/refresh/", {"refresh": tokens["refresh"]}, format="json")
    assert refresh.status_code == 401


def test_devices_list_and_remote_disconnect(api, db):
    first = register(api).json()["tokens"]
    second = login(api, "ahmed.bensalem").json()["tokens"]

    auth(api, second["access"])
    devices = api.get("/api/v1/me/devices/").json()
    assert len(devices) == 2
    assert sum(d["is_current"] for d in devices) == 1

    other = next(d for d in devices if not d["is_current"])
    assert api.post(f"/api/v1/me/devices/{other['id']}/revoke/").status_code == 204

    # L'autre appareil est coupé immédiatement, celui-ci continue
    assert api.get("/api/v1/me/").status_code == 200
    auth(api, first["access"])
    assert api.get("/api/v1/me/").status_code == 401


def test_cannot_disconnect_someone_elses_device(api, db):
    mine = register(api).json()["tokens"]
    register(api, first_name="Sonia")
    other_device = Device.objects.get(user__first_name="Sonia")
    auth(api, mine["access"])
    response = api.post(f"/api/v1/me/devices/{other_device.pk}/revoke/")
    assert response.status_code == 404
    other_device.refresh_from_db()
    assert other_device.revoked_at is None
