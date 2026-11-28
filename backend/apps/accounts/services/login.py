"""Connexion par identifiant + mot de passe (§6.1.1 et §6.6).

- L'identifiant peut être : l'identifiant généré (ahmed.benali), le téléphone, ou l'e-mail
  s'il a été vérifié.
- Après 5 échecs pour le même identifiant, la connexion est bloquée 15 minutes.
- Le message d'erreur ne dit jamais si c'est l'identifiant ou le mot de passe qui est faux.
"""

from datetime import timedelta

from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils import timezone

from apps.common.api.errors import ApiError

from ..models import LoginAttempt, User
from ..validators.contact import normalize_phone


def normalize_identifier(identifier: str) -> str:
    return (identifier or "").strip().lower()


def find_user(identifier: str, *, allow_unverified_email: bool = False) -> User | None:
    """Retrouve un compte. Pour se connecter, l'e-mail doit être vérifié ; pour récupérer
    son compte, un e-mail non vérifié suffit (le code envoyé prouve qu'on le reçoit)."""
    identifier = normalize_identifier(identifier)
    if not identifier:
        return None
    if "@" in identifier:
        users = User.objects.filter(email=identifier)
        if not allow_unverified_email:
            users = users.filter(is_email_verified=True)
        return users.first()
    if any(char.isdigit() for char in identifier) and "." not in identifier:
        try:
            phone = normalize_phone(identifier)
        except ValidationError:
            phone = None
        if phone:
            return User.objects.filter(phone=phone).first()
    return User.objects.filter(username=identifier).first()


def is_locked(identifier: str) -> bool:
    identifier = normalize_identifier(identifier)
    since = timezone.now() - timedelta(minutes=settings.LOGIN_LOCK_MINUTES)
    last_success = (
        LoginAttempt.objects.filter(identifier=identifier, success=True, at__gte=since)
        .order_by("-at")
        .values_list("at", flat=True)
        .first()
    )
    failures = LoginAttempt.objects.filter(identifier=identifier, success=False, at__gte=since)
    if last_success:
        failures = failures.filter(at__gt=last_success)
    return failures.count() >= settings.LOGIN_MAX_FAILURES


def authenticate(identifier: str, password: str, ip: str | None) -> User:
    """Renvoie le compte si tout est bon, sinon lève une ApiError claire."""
    key = normalize_identifier(identifier)
    if is_locked(key):
        raise ApiError(
            "account_locked",
            f"Trop d'essais. Réessaie dans {settings.LOGIN_LOCK_MINUTES} minutes.",
            status_code=429,
        )

    user = find_user(key)
    ok = user is not None and user.has_usable_password() and user.check_password(password)
    LoginAttempt.objects.create(identifier=key, ip=ip, success=ok)
    if not ok:
        raise ApiError(
            "invalid_credentials", "Identifiant ou mot de passe incorrect.", status_code=401
        )
    if not user.is_active:
        raise ApiError("account_suspended", "Ce compte est suspendu.", status_code=403)
    return user
