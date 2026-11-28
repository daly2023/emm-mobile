"""Authentification de chaque requête de l'API (réglée dans settings).

JWT classique + refus des tokens d'un appareil déconnecté (à distance ou par logout).
Ce fichier n'importe rien d'autre de l'app : DRF le charge pendant son propre démarrage.
"""

from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import InvalidToken

DEVICE_CLAIM = "device_id"


class DeviceJWTAuthentication(JWTAuthentication):
    def get_user(self, validated_token):
        from ..models import Device

        user = super().get_user(validated_token)
        device_id = validated_token.get(DEVICE_CLAIM)
        device = Device.objects.filter(pk=device_id, user=user).first() if device_id else None
        if device is None or device.is_revoked:
            raise InvalidToken("Cet appareil a été déconnecté.")
        return user
