"""Écran Validations de l'admin : départs à confirmer et demandes de joueur restantes."""

from rest_framework import serializers

from apps.club.models import Category, Season

from ..models import PlayerRequest, PlayerSeason


class PlayerExitSerializer(serializers.ModelSerializer):
    player_id = serializers.CharField(source="player.player_id")
    name = serializers.SerializerMethodField()
    category = serializers.CharField(source="category.code")
    section = serializers.CharField(source="category.section.code")
    removed_by = serializers.SerializerMethodField(help_text="Le coach qui l'a retiré du groupe")
    removed_at = serializers.SerializerMethodField()

    class Meta:
        model = PlayerSeason
        fields = ["id", "player_id", "name", "category", "section", "removed_by", "removed_at"]

    def get_name(self, registration) -> str:
        return f"{registration.player.first_name} {registration.player.last_name}"

    def _last_removal(self, registration):
        from apps.messaging.models import GroupPlayer

        return (
            GroupPlayer.objects.filter(
                player=registration.player,
                conversation__season=registration.season,
                left_at__isnull=False,
            )
            .select_related("removed_by")
            .order_by("-left_at")
            .first()
        )

    def get_removed_by(self, registration) -> str | None:
        removal = self._last_removal(registration)
        return removal.removed_by.get_full_name() if removal and removal.removed_by else None

    def get_removed_at(self, registration) -> str | None:
        removal = self._last_removal(registration)
        return serializers.DateTimeField().to_representation(removal.left_at) if removal else None


class PendingRequestSerializer(serializers.ModelSerializer):
    name = serializers.SerializerMethodField()
    section = serializers.CharField(source="section.code")
    requested_by = serializers.CharField(source="requested_by.get_full_name")
    age = serializers.SerializerMethodField(help_text="Âge retenu pour la saison en cours")
    suggested_category = serializers.SerializerMethodField(
        help_text="Catégorie proposée selon l'âge"
    )

    class Meta:
        model = PlayerRequest
        fields = [
            "id",
            "name",
            "code",
            "for_self",
            "relation",
            "birth_date",
            "age",
            "section",
            "requested_by",
            "suggested_category",
            "created_at",
        ]

    def get_name(self, request) -> str:
        return f"{request.first_name} {request.last_name}"

    def get_age(self, request) -> int | None:
        season = Season.get_current()
        return Category.age_in_season(request.birth_date, season) if season else None

    def get_suggested_category(self, request) -> str | None:
        season = Season.get_current()
        category = Category.suggest(request.section, request.birth_date, season) if season else None
        return str(category.pk) if category else None


class AcceptRequestSerializer(serializers.Serializer):
    category = serializers.PrimaryKeyRelatedField(queryset=Category.objects.filter(is_active=True))


class ReasonSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
