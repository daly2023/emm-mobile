"""Mot de passe oublié : code par e-mail, nouveau mot de passe, appareils déconnectés."""

import re

import pytest
from django.core import mail
from rest_framework.test import APIClient

from apps.accounts.models import User

PASSWORD = "Mahdia-2026!"
NEW_PASSWORD = "Makarem-Or-1937"
DEVICE = {"platform": "web", "name": "Chrome"}


@pytest.fixture
def api():
    return APIClient()


@pytest.fixture
def account(api, db):
    response = api.post(
        "/api/v1/auth/register/",
        {
            "first_name": "Ahmed",
            "last_name": "Ben Salem",
            "birth_date": "1998-03-14",
            "gender": "M",
            "email": "ahmed@mail.tn",
            "password": PASSWORD,
            "accept_terms": True,
            "device": DEVICE,
        },
        format="json",
    )
    assert response.status_code == 201
    return response.json()


def forgot(api, identifier):
    return api.post("/api/v1/auth/password/forgot/", {"identifier": identifier}, format="json")


def reset(api, code, password=NEW_PASSWORD, identifier="ahmed.bensalem"):
    return api.post(
        "/api/v1/auth/password/reset/",
        {"identifier": identifier, "code": code, "new_password": password},
        format="json",
    )


def code_from_last_email() -> str:
    return re.search(r"\b(\d{6})\b", mail.outbox[-1].body).group(1)


def login(api, password):
    return api.post(
        "/api/v1/auth/login/",
        {"identifier": "ahmed.bensalem", "password": password, "device": DEVICE},
        format="json",
    )


def test_code_is_sent_by_email(api, account):
    response = forgot(api, "ahmed.bensalem")
    assert response.status_code == 200
    assert len(mail.outbox) == 1
    assert mail.outbox[0].to == ["ahmed@mail.tn"]
    assert re.search(r"\b\d{6}\b", mail.outbox[0].body)


def test_unverified_email_can_be_used_as_identifier(api, account):
    assert forgot(api, "Ahmed@Mail.tn").status_code == 200
    assert len(mail.outbox) == 1


def test_same_answer_whether_the_account_exists_or_not(api, account):
    known = forgot(api, "ahmed.bensalem").json()
    unknown = forgot(api, "personne.inconnue").json()
    assert known == unknown
    assert len(mail.outbox) == 1  # rien n'est envoyé pour le compte inconnu


def test_account_without_email_gets_no_code(api, db):
    User.objects.create_user(first_name="Sami", last_name="Sansmail", password=PASSWORD)
    assert forgot(api, "sami.sansmail").status_code == 200
    assert mail.outbox == []


def test_reset_with_the_code_changes_the_password(api, account):
    forgot(api, "ahmed.bensalem")
    response = reset(api, code_from_last_email())
    assert response.status_code == 200
    assert login(api, PASSWORD).status_code == 401
    assert login(api, NEW_PASSWORD).status_code == 200


def test_reset_verifies_the_email(api, account):
    forgot(api, "ahmed.bensalem")
    reset(api, code_from_last_email())
    assert User.objects.get().is_email_verified


def test_reset_disconnects_all_devices(api, account):
    forgot(api, "ahmed.bensalem")
    reset(api, code_from_last_email())
    api.credentials(HTTP_AUTHORIZATION=f"Bearer {account['tokens']['access']}")
    assert api.get("/api/v1/me/").status_code == 401


def test_wrong_code_is_refused_and_counted(api, account):
    forgot(api, "ahmed.bensalem")
    good = code_from_last_email()
    wrong = "000000" if good != "000000" else "111111"
    for _ in range(5):
        response = reset(api, wrong)
        assert response.status_code == 400
        assert response.json()["code"] == "invalid_code"
    # Après 5 essais ratés, même le bon code ne marche plus
    assert reset(api, good).status_code == 400


def test_weak_password_keeps_the_code_usable(api, account):
    forgot(api, "ahmed.bensalem")
    code = code_from_last_email()
    response = reset(api, code, password="12345678")
    assert response.status_code == 400
    assert "new_password" in response.json()["fields"]
    assert reset(api, code).status_code == 200  # le code n'a pas été gaspillé


def test_code_works_only_once(api, account):
    forgot(api, "ahmed.bensalem")
    code = code_from_last_email()
    assert reset(api, code).status_code == 200
    assert reset(api, code, password="Autre-Mot-De-Passe-9").status_code == 400


def test_new_request_cancels_the_previous_code(api, account):
    forgot(api, "ahmed.bensalem")
    first = code_from_last_email()
    forgot(api, "ahmed.bensalem")
    second = code_from_last_email()
    if first != second:
        assert reset(api, first).status_code == 400
    assert reset(api, second).status_code == 200
