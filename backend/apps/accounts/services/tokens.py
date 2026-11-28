"""Tokens JWT liés à un appareil (§6.5 et §6.6).

- access : 15 min, refresh : 30 jours, avec rotation et liste noire (simplejwt).
- Chaque token porte `device_id`. Un appareil déconnecté (à distance ou par logout)
  rend tous ses tokens inutilisables immédiatement.
- Si un ancien refresh déjà remplacé est réutilisé, c'est le signe d'un vol :
  l'appareil entier est déconnecté.
"""

from django.utils import timezone
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken
from rest_framework_simplejwt.tokens import RefreshToken, UntypedToken

from apps.common.api.errors import ApiError

from ..models import Device
from .authentication import DEVICE_CLAIM


def open_session(user, *, platform: str, name: str = "", app_version: str = "", ip=None) -> dict:
    """Crée l'appareil et ses premiers tokens."""
    device = Device.objects.create(
        user=user,
        platform=platform,
        name=name[:100],
        app_version=app_version[:20],
        last_ip=ip,
        last_seen_at=timezone.now(),
    )
    refresh = RefreshToken.for_user(user)
    refresh[DEVICE_CLAIM] = str(device.pk)
    device.refresh_jti = refresh["jti"]
    device.save(update_fields=["refresh_jti", "updated_at"])
    return {"access": str(refresh.access_token), "refresh": str(refresh), "device_id": device.pk}


def _payload(raw: str) -> dict | None:
    try:
        return UntypedToken(raw).payload  # vérifie la signature et la date, pas la liste noire
    except TokenError:
        return None


def _device_from_token(raw: str) -> Device | None:
    payload = _payload(raw)
    device_id = payload.get(DEVICE_CLAIM) if payload else None
    return Device.objects.filter(pk=device_id).first() if device_id else None


def _is_blacklisted(raw: str) -> bool:
    payload = _payload(raw)
    if not payload:
        return False
    return BlacklistedToken.objects.filter(token__jti=payload.get("jti")).exists()


def revoke_device(device: Device) -> None:
    if device.revoked_at is None:
        device.revoked_at = timezone.now()
        device.save(update_fields=["revoked_at", "updated_at"])


def rotate(raw_refresh: str, ip=None) -> dict:
    """Nouveau couple de tokens à partir d'un refresh valide."""
    try:
        refresh = RefreshToken(raw_refresh)  # vérifie aussi la liste noire
    except TokenError as exc:
        if _is_blacklisted(raw_refresh):
            # Ancien refresh réutilisé : on coupe l'appareil entier par sécurité.
            device = _device_from_token(raw_refresh)
            if device:
                revoke_device(device)
        raise ApiError("session_expired", "Session expirée, reconnecte-toi.", 401) from exc

    device = Device.objects.filter(pk=refresh.get(DEVICE_CLAIM)).first()
    if device is None or device.is_revoked or not device.user.is_active:
        raise ApiError("session_expired", "Session expirée, reconnecte-toi.", 401)

    refresh.blacklist()
    refresh.set_jti()
    refresh.set_exp()
    refresh.set_iat()
    refresh.outstand()

    device.refresh_jti = refresh["jti"]
    device.last_seen_at = timezone.now()
    device.last_ip = ip or device.last_ip
    device.save(update_fields=["refresh_jti", "last_seen_at", "last_ip", "updated_at"])
    return {"access": str(refresh.access_token), "refresh": str(refresh)}


def close_session(raw_refresh: str) -> None:
    """Déconnexion de cet appareil."""
    device = _device_from_token(raw_refresh)
    try:
        RefreshToken(raw_refresh).blacklist()
    except TokenError:
        pass
    if device:
        revoke_device(device)
