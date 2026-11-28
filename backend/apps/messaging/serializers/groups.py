"""Groupes du coach : liste, détail, ajout par ID, propositions."""

from rest_framework import serializers

from apps.club.models import Category

from ..models import Conversation, GroupInvitation, GroupPlayer
from ..services.access import can_manage


class CategorySerializer(serializers.ModelSerializer):
    section = serializers.CharField(source="section.code")
    name = serializers.CharField(source="name_fr")

    class Meta:
        model = Category
        fields = ["id", "code", "name", "section"]


class GroupSerializer(serializers.ModelSerializer):
    category = CategorySerializer()
    season = serializers.CharField(source="season.name")
    players_count = serializers.SerializerMethodField()
    can_manage = serializers.SerializerMethodField()
    my_role = serializers.SerializerMethodField(help_text="staff, player, parent")

    class Meta:
        model = Conversation
        fields = [
            "id",
            "title",
            "category",
            "season",
            "players_count",
            "can_manage",
            "is_read_only",
            "my_role",
        ]

    def get_players_count(self, group) -> int:
        return group.group_players.filter(left_at__isnull=True).count()

    def get_can_manage(self, group) -> bool:
        return can_manage(self.context["request"].user, group)

    def get_my_role(self, group) -> str:
        user = self.context["request"].user
        if self.get_can_manage(group):
            return "staff"
        participation = group.participants.filter(user=user, left_at__isnull=True).first()
        return participation.member_role if participation else "staff"


class GroupPlayerSerializer(serializers.ModelSerializer):
    player_id = serializers.CharField(source="player.player_id")
    first_name = serializers.CharField(source="player.first_name")
    last_name = serializers.CharField(source="player.last_name")
    category = serializers.SerializerMethodField()
    has_account = serializers.SerializerMethodField(
        help_text="Faux pour un enfant géré par ses parents"
    )

    class Meta:
        model = GroupPlayer
        fields = ["player_id", "first_name", "last_name", "category", "is_upgraded", "has_account"]

    def get_category(self, membership) -> str | None:
        group = membership.conversation
        registration = (
            membership.player.seasons.filter(season=group.season).select_related("category").first()
        )
        return registration.category.code if registration else None

    def get_has_account(self, membership) -> bool:
        return membership.player.user_id is not None


class InvitationSummarySerializer(serializers.ModelSerializer):
    name = serializers.CharField(source="user.get_full_name")

    class Meta:
        model = GroupInvitation
        fields = ["id", "name", "created_at"]


class GroupDetailSerializer(GroupSerializer):
    players = serializers.SerializerMethodField()
    pending_invitations = serializers.SerializerMethodField(help_text="Visible du staff seulement")

    class Meta(GroupSerializer.Meta):
        fields = [*GroupSerializer.Meta.fields, "players", "pending_invitations"]

    def get_players(self, group) -> list:
        memberships = (
            group.group_players.filter(left_at__isnull=True)
            .select_related("player", "conversation__season")
            .order_by("player__last_name", "player__first_name")
        )
        return GroupPlayerSerializer(memberships, many=True).data

    def get_pending_invitations(self, group) -> list:
        if not self.get_can_manage(group):
            return []
        invitations = group.invitations.filter(status="pending").select_related("user")
        return InvitationSummarySerializer(invitations, many=True).data


class CreateGroupSerializer(serializers.Serializer):
    category = serializers.PrimaryKeyRelatedField(queryset=Category.objects.filter(is_active=True))
    title = serializers.CharField(max_length=80, required=False, allow_blank=True, default="")


class MemberCodeSerializer(serializers.Serializer):
    code = serializers.CharField(max_length=20, help_text="ID membre, ex. M-482137")


class PlanSerializer(serializers.Serializer):
    outcome = serializers.CharField(help_text="register, add, upgrade, invite, already_member…")
    allowed = serializers.BooleanField()
    message = serializers.CharField()
    name = serializers.CharField(allow_blank=True)
    category = serializers.CharField(allow_null=True, source="category_code")
    player_id = serializers.SerializerMethodField()

    def get_player_id(self, plan) -> str | None:
        return plan.player.player_id if plan.player else None


class MyInvitationSerializer(serializers.ModelSerializer):
    group = serializers.CharField(source="conversation.title")
    category = serializers.CharField(source="conversation.category.code")
    section = serializers.CharField(source="conversation.section.code")
    invited_by = serializers.SerializerMethodField()

    class Meta:
        model = GroupInvitation
        fields = ["id", "group", "category", "section", "invited_by", "created_at"]

    def get_invited_by(self, invitation) -> str | None:
        return invitation.invited_by.get_full_name() if invitation.invited_by else None
