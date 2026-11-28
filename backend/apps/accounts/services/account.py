"""Gestion de son propre compte (écran 33 · Mon compte).

- Modifier son e-mail ou son téléphone : il redevient « non vérifié ».
- Vérifier son e-mail avec un code à 6 chiffres.
- Changer son mot de passe : les AUTRES appareils sont déconnectés.
- Supprimer son compte (exigé par Apple, §6.7) : le compte est anonymisé.
  L'historique du club (fiche joueur, saisons) est conservé, sans lien vers la personne.
"""

import uuid

from django.contrib.auth import password_validation
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.common.api.errors import ApiError

from ..models import User, VerificationCode
from .delivery import send_code_by_email


def update_contact(user: User, **changes) -> User:
    """Applique e-mail / téléphone (déjà nettoyés et vérifiés uniques par le serializer)."""
    fields = ["updated_at"]
    if "email" in changes and changes["email"] != user.email:
        user.email = changes["email"]
        user.is_email_verified = False
        fields += ["email", "is_email_verified"]
    if "phone" in changes and changes["phone"] != user.phone:
        user.phone = changes["phone"]
        user.is_phone_verified = False
        fields += ["phone", "is_phone_verified"]
    if "language" in changes:
        user.language = changes["language"]
        fields.append("language")
    user.save(update_fields=fields)
    return user


def send_email_verification(user: User) -> None:
    if not user.email:
        raise ApiError("no_email", "Ajoute d'abord un e-mail à ton compte.")
    if user.is_email_verified:
        raise ApiError("already_verified", "Ton e-mail est déjà vérifié.")
    send_code_by_email(user, VerificationCode.Purpose.VERIFY)


def confirm_email(user: User, code: str) -> User:
    pending = (
        VerificationCode.objects.filter(
            user=user,
            purpose=VerificationCode.Purpose.VERIFY,
            used_at__isnull=True,
            expires_at__gt=timezone.now(),
        )
        .order_by("-created_at")
        .first()
    )
    if pending is None or not pending.verify(code.strip()):
        raise ApiError("invalid_code", "Code incorrect ou expiré. Demande un nouveau code.")
    user.is_email_verified = True
    user.save(update_fields=["is_email_verified", "updated_at"])
    return user


def _check_current_password(user: User, password: str) -> None:
    if not user.has_usable_password() or not user.check_password(password):
        raise ValidationError({"current_password": ["Mot de passe actuel incorrect."]})


def revoke_other_devices(user: User, current_device_id) -> int:
    devices = user.devices.filter(revoked_at__isnull=True)
    if current_device_id:
        devices = devices.exclude(pk=current_device_id)
    return devices.update(revoked_at=timezone.now())


def change_password(
    user: User, current_password: str, new_password: str, current_device_id
) -> None:
    _check_current_password(user, current_password)
    try:
        password_validation.validate_password(new_password, user=user)
    except DjangoValidationError as exc:
        raise ValidationError({"new_password": exc.messages}) from exc
    user.set_password(new_password)
    user.save(update_fields=["password", "updated_at"])
    revoke_other_devices(user, current_device_id)


@transaction.atomic
def delete_account(user: User, password: str) -> None:
    _check_current_password(user, password)

    # Fin des demandes de joueur en attente, et la fiche joueur n'est plus liée au compte
    user.player_requests.filter(status="pending").update(status="cancelled")
    if hasattr(user, "player"):
        player = user.player
        player.user = None
        player.save(update_fields=["user", "updated_at"])

    user.social_accounts.all().delete()
    user.devices.filter(revoked_at__isnull=True).update(revoked_at=timezone.now())
    user.assignments.filter(valid_to__isnull=True).update(valid_to=timezone.localdate())

    # Anonymisation : plus aucune donnée personnelle sur le compte
    user.first_name = "Compte"
    user.last_name = "Supprimé"
    user.username = f"supprime.{uuid.uuid4().hex[:12]}"
    user.email = None
    user.phone = None
    user.is_email_verified = False
    user.is_phone_verified = False
    user.birth_date = None
    user.gender = ""
    user.status = User.Status.DELETED
    user.set_unusable_password()
    user.save()
