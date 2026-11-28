"""Profil de la personne connectée et ses appareils (écrans 03 bis et 33)."""

from rest_framework import serializers

from ..models import Device, User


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
