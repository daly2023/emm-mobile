"""Codes de vérification et codes de récupération au club."""

from datetime import timedelta

from django.utils import timezone

from apps.accounts.models import RecoveryCode, VerificationCode


def test_verification_code_works_once(make_user):
    user = make_user()
    obj, code = VerificationCode.issue(user, "email", "verify")
    assert len(code) == 6
    assert code not in obj.code_hash  # seule l'empreinte est gardée
    assert obj.verify(code)
    assert not obj.verify(code)  # déjà utilisé


def test_verification_code_blocks_after_five_wrong_tries(make_user):
    user = make_user()
    obj, code = VerificationCode.issue(user, "email", "verify")
    for _ in range(5):
        assert not obj.verify("000000" if code != "000000" else "111111")
    assert not obj.verify(code)


def test_expired_code_is_refused(make_user):
    user = make_user()
    obj, code = VerificationCode.issue(user, "email", "verify")
    obj.expires_at = timezone.now() - timedelta(seconds=1)
    obj.save()
    assert not obj.verify(code)


def test_new_code_cancels_the_previous_one(make_user):
    user = make_user()
    first, first_code = VerificationCode.issue(user, "email", "password_reset")
    VerificationCode.issue(user, "email", "password_reset")
    first.refresh_from_db()
    assert not first.verify(first_code)


def test_recovery_code_is_single_use(make_user):
    user, admin = make_user(), make_user("Admin", "Club")
    obj, code = RecoveryCode.issue(user, created_by=admin)
    assert obj.verify(code)
    assert not obj.verify(code)


def test_wrong_recovery_code_burns_it(make_user):
    user, admin = make_user(), make_user("Admin", "Club")
    obj, code = RecoveryCode.issue(user, created_by=admin)
    assert not obj.verify("0000-0000" if code != "0000-0000" else "1111-1111")
    assert not obj.verify(code)
