"""Groupes du coach (écran 21) : liste, création, détail, ajout par ID, retrait."""

from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiParameter, extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common.api.errors import ApiError
from apps.members.models import Player

from ..models import Conversation
from ..serializers.groups import (
    CategorySerializer,
    CreateGroupSerializer,
    GroupDetailSerializer,
    GroupSerializer,
    MemberCodeSerializer,
    PlanSerializer,
)
from ..services import membership
from ..services.access import can_manage, can_view, manageable_categories, visible_groups
from ..services.groups import create_group


def _group_for(request, group_id, *, manage=False) -> Conversation:
    group = get_object_or_404(Conversation, pk=group_id, kind=Conversation.Kind.GROUP)
    allowed = can_manage(request.user, group) if manage else can_view(request.user, group)
    if not allowed:
        # 404 plutôt que 403 : on ne révèle pas l'existence d'un groupe aux autres
        raise ApiError("not_found", "Groupe introuvable.", status_code=404)
    return group


class GroupListView(APIView):
    @extend_schema(responses={200: GroupSerializer(many=True)})
    def get(self, request):
        """Les groupes que je gère (staff) ou dont je fais partie (joueur, parent)."""
        groups = visible_groups(request.user)
        return Response(GroupSerializer(groups, many=True, context={"request": request}).data)

    @extend_schema(request=CreateGroupSerializer, responses={201: GroupSerializer})
    def post(self, request):
        serializer = CreateGroupSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        group = create_group(request.user, **serializer.validated_data)
        return Response(
            GroupSerializer(group, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )


class ManageableCategoriesView(APIView):
    @extend_schema(responses={200: CategorySerializer(many=True)})
    def get(self, request):
        """Catégories où je peux créer un groupe."""
        return Response(CategorySerializer(manageable_categories(request.user), many=True).data)


class GroupDetailView(APIView):
    @extend_schema(responses={200: GroupDetailSerializer})
    def get(self, request, group_id):
        group = _group_for(request, group_id)
        return Response(GroupDetailSerializer(group, context={"request": request}).data)


class LookupView(APIView):
    @extend_schema(
        parameters=[OpenApiParameter("code", str, description="ID membre, ex. M-482137")],
        responses={200: PlanSerializer},
    )
    def get(self, request, group_id):
        """Aperçu avant l'ajout : qui est-ce, et que va-t-il se passer ?"""
        group = _group_for(request, group_id, manage=True)
        plan = membership.plan_addition(group, request.query_params.get("code", ""))
        return Response(PlanSerializer(plan).data)


class AddMemberView(APIView):
    @extend_schema(request=MemberCodeSerializer, responses={200: PlanSerializer})
    def post(self, request, group_id):
        group = _group_for(request, group_id, manage=True)
        serializer = MemberCodeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        plan = membership.add_by_code(group, serializer.validated_data["code"], by=request.user)
        return Response(PlanSerializer(plan).data)


class AddWholeCategoryView(APIView):
    @extend_schema(
        request=None,
        responses={200: inline_serializer("Added", {"added": serializers.IntegerField()})},
    )
    def post(self, request, group_id):
        group = _group_for(request, group_id, manage=True)
        return Response({"added": membership.add_whole_category(group, by=request.user)})


class RemovePlayerView(APIView):
    @extend_schema(
        request=None,
        responses={
            200: inline_serializer(
                "Removed", {"result": serializers.CharField(), "message": serializers.CharField()}
            )
        },
    )
    def post(self, request, group_id, player_id):
        group = _group_for(request, group_id, manage=True)
        player = get_object_or_404(Player, player_id=player_id)
        result = membership.remove_player(group, player, by=request.user)
        message = (
            "Retiré du groupe. L'administration va confirmer son départ du club."
            if result == "exit_pending"
            else "Retiré du groupe. Il reste joueur de sa catégorie."
        )
        return Response({"result": result, "message": message})
