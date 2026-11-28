"""Mot de passe oublié (écrans 32 bis et 31).

1. La personne donne son identifiant, son téléphone ou son e-mail.
2. Si le compte a un e-mail, un code à 6 chiffres y est envoyé (10 min, 5 essais).
   La réponse est TOUJOURS la même, que le compte existe ou non : impossible de deviner
   qui est inscrit.
3. Avec le code, elle choisit elle-même son nouveau mot de passe.
   Tous ses appareils sont alors déconnectés par sécurité.
"""

from django.contrib.auth import password_validation
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.common.api.errors import ApiError

from ..models import VerificationCode
from .delivery import send_code_by_email
from .login import find_user

GENERIC_MESSAGE = (
    "Si un compte correspond et qu'il a un e-mail, un code vient d'y être envoyé. "
    "Sans e-mail, rends-toi au club pour récupérer ton compte."
)
INVALID_CODE = ApiError("invalid_code", "Code incorrect ou expiré. Demande un nouveau code.")


def request_reset(identifier: str) -> str:
    user = find_user(identifier, allow_unverified_email=True)
    if user is not None and user.is_active:
        send_code_by_email(user, VerificationCode.Purpose.PASSWORD_RESET)
    return GENERIC_MESSAGE


def confirm_reset(identifier: str, code: str, new_password: str) -> None:
    user = find_user(identifier, allow_unverified_email=True)
    if user is None or not user.is_active:
        raise INVALID_CODE

    # 1. Le mot de passe d'abord : s'il est refusé, le code reste utilisable.
    try:
        password_validation.validate_password(new_password, user=user)
    except DjangoValidationError as exc:
        raise ValidationError({"new_password": exc.messages}) from exc

    # 2. Le code. Pas de transaction ici : chaque essai raté doit rester compté.
    pending = (
        VerificationCode.objects.filter(
            user=user,
            purpose=VerificationCode.Purpose.PASSWORD_RESET,
            used_at__isnull=True,
            expires_at__gt=timezone.now(),
        )
        .order_by("-created_at")
        .first()
    )
    if pending is None or not pending.verify(code.strip()):
        raise INVALID_CODE

    _apply_new_password(user, new_password, verified_email=pending.channel == "email")


@transaction.atomic
def _apply_new_password(user, new_password: str, *, verified_email: bool) -> None:
    user.set_password(new_password)
    user.save(update_fields=["password", "updated_at"])

    # Le code a servi à prouver que l'e-mail appartient bien à la personne
    if verified_email and not user.is_email_verified:
        user.is_email_verified = True
        user.save(update_fields=["is_email_verified", "updated_at"])

    # Par sécurité, tous les appareils connectés sont déconnectés
    user.devices.filter(revoked_at__isnull=True).update(revoked_at=timezone.now())
