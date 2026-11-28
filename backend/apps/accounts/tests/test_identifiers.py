"""Identifiant de connexion généré et ID membre (§6.1)."""

import pytest
from django.contrib.auth.hashers import identify_hasher
from django.core.exceptions import ValidationError
from django.db import IntegrityError

from apps.accounts.models import User
from apps.accounts.services.identifiers import MEMBER_CODE_PATTERN, username_base


def test_username_is_generated_from_real_name(make_user):
    user = make_user("Ahmed", "Ben Ali")
    assert user.username == "ahmed.benali"


def test_username_gets_a_number_when_taken(make_user):
    make_user("Ahmed", "Ben Ali")
    second = make_user("Ahmed", "Ben Ali")
    third = make_user("ahmed", "BEN ALI")
    assert second.username == "ahmed.benali2"
    assert third.username == "ahmed.benali3"


def test_arabic_name_gives_a_latin_username():
    assert username_base("أحمد", "بن علي") == "ahmd.bnali"


def test_accents_are_removed():
    assert username_base("Hédi", "Ben Saïd") == "hedi.bensaid"


def test_member_code_format_and_uniqueness(make_user):
    users = [make_user("Joueur", f"Test{chr(65 + i)}") for i in range(20)]
    codes = {u.member_code for u in users}
    assert len(codes) == 20
    assert all(MEMBER_CODE_PATTERN.match(code) for code in codes)


def test_member_code_and_username_do_not_change_on_save(make_user):
    user = make_user()
    code, username = user.member_code, user.username
    user.first_name = "Karim"
    user.save()
    assert (user.member_code, user.username) == (code, username)


def test_names_are_cleaned_on_save(make_user):
    user = make_user("  ahmed ", "BEN ALI")
    assert (user.first_name, user.last_name) == ("Ahmed", "Ben Ali")


def test_fake_name_cannot_be_saved(make_user):
    with pytest.raises(ValidationError):
        make_user("Makarem1928", "Fan")


def test_email_and_phone_are_optional_and_unique(make_user):
    make_user("Sami", "Trabelsi")
    make_user("Rami", "Trabelsi")  # deux comptes sans e-mail ni téléphone : autorisé
    user = make_user("Hela", "Mansour", email=" Hela@Mail.TN ", phone="22 123 456")
    assert user.email == "hela@mail.tn"
    assert user.phone == "+21622123456"
    with pytest.raises(IntegrityError):
        make_user("Hela", "Autre", email="hela@mail.tn")


def test_duplicate_phone_written_differently_gives_a_clear_error(make_user):
    # Le contrôle des formulaires (admin, plus tard l'API) nettoie le numéro AVANT de
    # vérifier qu'il est libre : « +216 22 123 456 » = « 22 123 456 ».
    make_user("Rania", "Kefi", phone="22 123 456")
    other = make_user("Sonia", "Kefi")
    other.phone = "+216 22 123 456"
    with pytest.raises(ValidationError) as error:
        other.full_clean()
    assert "phone" in error.value.message_dict


def test_password_is_stored_with_argon2(make_user):
    user = make_user()
    assert identify_hasher(user.password).algorithm == "argon2"
    assert user.check_password("Mahdia-2026!")


def test_social_only_account_has_no_usable_password(db):
    user = User.objects.create_user(first_name="Nour", last_name="Gharbi")
    assert not user.has_usable_password()


def test_suspended_user_is_not_active(make_user):
    user = make_user(status=User.Status.SUSPENDED)
    assert not user.is_active
