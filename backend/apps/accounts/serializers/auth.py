"""Inscription, connexion, renouvellement et déconnexion (écrans 03 et 32)."""

from django.contrib.auth import password_validation
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from apps.club.models import Section

from ..models import Device, User
from ..validators.contact import normalize_email, normalize_phone
from ..validators.names import normalize_name


class DeviceInfoSerializer(serializers.Serializer):
    platform = serializers.ChoiceField(choices=Device.Platform.choices)
    name = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")
    app_version = serializers.CharField(max_length=20, required=False, allow_blank=True, default="")


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, style={"input_type": "password"})
    birth_date = serializers.DateField()
    accept_terms = serializers.BooleanField(write_only=True)
    is_player = serializers.BooleanField(write_only=True, required=False, default=False)
    player_section = serializers.SlugRelatedField(
        slug_field="code",
        queryset=Section.objects.all(),
        write_only=True,
        required=False,
        allow_null=True,
        help_text="Code de la section (FB, HB) si « Je suis joueur du club ».",
    )
    device = DeviceInfoSerializer(write_only=True)

    class Meta:
        model = User
        fields = [
            "first_name",
            "last_name",
            "birth_date",
            "gender",
            "email",
            "phone",
            "password",
            "accept_terms",
            "is_player",
            "player_section",
            "device",
        ]
        extra_kwargs = {"gender": {"required": True, "allow_blank": False}}

    # Le nettoyage se fait AVANT le contrôle d'unicité : « 22 123 456 » = « +21622123456 »
    def to_internal_value(self, data):
        data = data.copy() if hasattr(data, "copy") else dict(data)
        for field, normalize in (("email", normalize_email), ("phone", normalize_phone)):
            if data.get(field) in ("", None):
                data[field] = None
                continue
            try:
                data[field] = normalize(data[field])
            except DjangoValidationError as exc:
                raise serializers.ValidationError({field: exc.messages}) from exc
        return super().to_internal_value(data)

    def validate_first_name(self, value):
        return self._name(value)

    def validate_last_name(self, value):
        return self._name(value)

    @staticmethod
    def _name(value):
        try:
            return normalize_name(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages) from exc

    def validate_accept_terms(self, value):
        if not value:
            raise serializers.ValidationError("Tu dois accepter les conditions d'utilisation.")
        return value

    def validate(self, attrs):
        if attrs.get("is_player") and not attrs.get("player_section"):
            raise serializers.ValidationError(
                {"player_section": "Choisis ta section (Football ou Handball)."}
            )
        candidate = User(
            first_name=attrs["first_name"],
            last_name=attrs["last_name"],
            email=attrs.get("email"),
        )
        try:
            password_validation.validate_password(attrs["password"], user=candidate)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"password": exc.messages}) from exc
        return attrs


class LoginSerializer(serializers.Serializer):
    identifier = serializers.CharField(help_text="Identifiant, téléphone ou e-mail vérifié.")
    password = serializers.CharField(style={"input_type": "password"})
    device = DeviceInfoSerializer()


class ForgotPasswordSerializer(serializers.Serializer):
    identifier = serializers.CharField(help_text="Identifiant, téléphone ou e-mail.")


class ResetPasswordSerializer(serializers.Serializer):
    identifier = serializers.CharField()
    code = serializers.CharField(max_length=12, help_text="Code à 6 chiffres reçu par e-mail.")
    new_password = serializers.CharField(style={"input_type": "password"})


class MessageSerializer(serializers.Serializer):
    detail = serializers.CharField()


class RefreshSerializer(serializers.Serializer):
    refresh = serializers.CharField()


class TokensSerializer(serializers.Serializer):
    access = serializers.CharField()
    refresh = serializers.CharField()
