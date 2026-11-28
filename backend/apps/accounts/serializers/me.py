"""Profil de la personne connectée et ses appareils (écrans 03 bis et 33)."""

from rest_framework import serializers

from ..models import Device, User
from .mixins import NormalizedContactMixin


class MeSerializer(serializers.ModelSerializer):
    player_request_status = serializers.SerializerMethodField(
        help_text="Statut de la dernière demande « Je suis joueur » (ou null)."
    )

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "member_code",
            "first_name",
            "last_name",
            "birth_date",
            "gender",
            "language",
            "email",
            "is_email_verified",
            "phone",
            "is_phone_verified",
            "player_request_status",
        ]
        read_only_fields = fields

    def get_player_request_status(self, user) -> str | None:
        request = user.player_requests.filter(for_self=True).order_by("-created_at").first()
        return request.status if request else None


class MeUpdateSerializer(NormalizedContactMixin, serializers.ModelSerializer):
    """Ce que la personne peut modifier elle-même. Les vrais noms et la date de naissance
    ne se modifient pas ici : ils servent à reconnaître les joueurs."""

    class Meta:
        model = User
        fields = ["email", "phone", "language"]
        extra_kwargs = {
            "email": {"required": False, "allow_null": True},
            "phone": {"required": False, "allow_null": True},
            "language": {"required": False},
        }


class CodeSerializer(serializers.Serializer):
    code = serializers.CharField(max_length=12, help_text="Code à 6 chiffres reçu par e-mail.")


class ChangePasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(style={"input_type": "password"})
    new_password = serializers.CharField(style={"input_type": "password"})


class DeleteAccountSerializer(serializers.Serializer):
    password = serializers.CharField(
        style={"input_type": "password"}, help_text="Mot de passe actuel, pour confirmer."
    )


class DeviceSerializer(serializers.ModelSerializer):
    is_current = serializers.SerializerMethodField()

    class Meta:
        model = Device
        fields = [
            "id",
            "name",
            "platform",
            "app_version",
            "last_seen_at",
            "created_at",
            "is_current",
        ]
        read_only_fields = fields

    def get_is_current(self, device) -> bool:
        return str(device.pk) == self.context.get("current_device_id")
