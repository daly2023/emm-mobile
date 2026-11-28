"""Description du format des capacités, pour la documentation de l'API (§5.6)."""

from rest_framework import serializers


class ScopeSerializer(serializers.Serializer):
    section = serializers.CharField(allow_null=True, help_text="FB, HB, ou null = tout le club")
    category = serializers.CharField(allow_null=True, help_text="U13…, ou null = toute la section")


class RoleSerializer(ScopeSerializer):
    role = serializers.CharField(help_text="coach, admin…")
    name = serializers.CharField()
    season = serializers.CharField(allow_null=True)


class PlayerInfoSerializer(serializers.Serializer):
    player_id = serializers.CharField()
    section = serializers.CharField()
    season = serializers.CharField(allow_null=True)
    category = serializers.CharField(allow_null=True)
    status = serializers.CharField(allow_null=True)


class CapabilitiesSerializer(serializers.Serializer):
    roles = RoleSerializer(many=True)
    is_player = serializers.BooleanField()
    player = PlayerInfoSerializer(allow_null=True)
    children = serializers.ListField(
        child=serializers.CharField(), help_text="ID joueur des enfants"
    )
    permissions = serializers.DictField(
        child=ScopeSerializer(many=True), help_text="code de permission → périmètres"
    )
    features = serializers.ListField(child=serializers.CharField())
