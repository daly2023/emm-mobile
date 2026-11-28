"""Écran Validations de l'admin (onglet Validations).

- Départs à confirmer : `players.exits.review` sur la catégorie du joueur.
- Demandes de joueur restantes : `players.requests.review` sur la section demandée.
Chaque liste ne montre que ce que la personne a le droit de traiter.
"""

from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.access.services import has_perm
from apps.club.models import Season
from apps.common.api.errors import ApiError

from ..models import PlayerRequest, PlayerSeason
from ..serializers.validations import (
    AcceptRequestSerializer,
    PendingRequestSerializer,
    PlayerExitSerializer,
    ReasonSerializer,
)
from ..services import accept_request, reject_request
from ..services.exits import confirm_exit, restore_player

EXITS = "players.exits.review"
REQUESTS = "players.requests.review"


def _forbidden():
    return ApiError("not_found", "Introuvable.", status_code=404)


def _exit_for(request, registration_id) -> PlayerSeason:
    registration = get_object_or_404(
        PlayerSeason.objects.select_related("category", "player", "season"), pk=registration_id
    )
    if not has_perm(request.user, EXITS, category=registration.category):
        raise _forbidden()
    return registration


def _request_for(request, request_id) -> PlayerRequest:
    player_request = get_object_or_404(PlayerRequest, pk=request_id)
    if not has_perm(request.user, REQUESTS, section=player_request.section):
        raise _forbidden()
    return player_request


class PlayerExitListView(APIView):
    @extend_schema(responses={200: PlayerExitSerializer(many=True)})
    def get(self, request):
        season = Season.get_current()
        pending = (
            PlayerSeason.objects.filter(season=season, status=PlayerSeason.Status.EXIT_PENDING)
            .select_related("player", "category__section", "season")
            .order_by("-updated_at")
        )
        visible = [r for r in pending if has_perm(request.user, EXITS, category=r.category)]
        return Response(PlayerExitSerializer(visible, many=True).data)


class ConfirmExitView(APIView):
    @extend_schema(request=ReasonSerializer, responses={200: PlayerExitSerializer})
    def post(self, request, registration_id):
        registration = _exit_for(request, registration_id)
        serializer = ReasonSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        registration = confirm_exit(registration, by=request.user, **serializer.validated_data)
        return Response(PlayerExitSerializer(registration).data)


class RestorePlayerView(APIView):
    @extend_schema(request=None, responses={200: PlayerExitSerializer})
    def post(self, request, registration_id):
        registration = restore_player(_exit_for(request, registration_id), by=request.user)
        return Response(PlayerExitSerializer(registration).data)


class PendingRequestListView(APIView):
    @extend_schema(responses={200: PendingRequestSerializer(many=True)})
    def get(self, request):
        pending = PlayerRequest.objects.filter(status=PlayerRequest.Status.PENDING).select_related(
            "section", "requested_by"
        )
        visible = [r for r in pending if has_perm(request.user, REQUESTS, section=r.section)]
        return Response(PendingRequestSerializer(visible, many=True).data)


class AcceptPendingRequestView(APIView):
    @extend_schema(request=AcceptRequestSerializer, responses={200: PendingRequestSerializer})
    def post(self, request, request_id):
        player_request = _request_for(request, request_id)
        serializer = AcceptRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        accept_request(
            player_request,
            category=serializer.validated_data["category"],
            decided_by=request.user,
            via=PlayerRequest.DecidedVia.ADMIN,
        )
        player_request.refresh_from_db()
        return Response(PendingRequestSerializer(player_request).data)


class RejectPendingRequestView(APIView):
    @extend_schema(request=ReasonSerializer, responses={200: PendingRequestSerializer})
    def post(self, request, request_id):
        player_request = _request_for(request, request_id)
        serializer = ReasonSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        reject_request(player_request, decided_by=request.user, **serializer.validated_data)
        player_request.refresh_from_db()
        return Response(PendingRequestSerializer(player_request).data)
