"""Planning et présences (écrans 22 et 23)."""

from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.utils import OpenApiParameter, extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.club.models import Season
from apps.common.api.errors import ApiError
from apps.messaging.models import Conversation

from ..models import Session
from ..serializers.sessions import (
    AttendanceSheetSerializer,
    CreateSessionSerializer,
    TrainingSessionDetailSerializer,
    TrainingSessionSerializer,
)
from ..services import attendance
from ..services.access import (
    can_manage_sessions,
    can_mark,
    can_see_sessions,
    categories_with_sessions,
)


def _not_found():
    return ApiError("not_found", "Introuvable.", status_code=404)


def _visible_sessions(user):
    """Séances des groupes de la saison en cours que je gère ou où je fais l'appel."""
    categories = {c.pk for c in categories_with_sessions(user)}
    return Session.objects.filter(
        season=Season.get_current(), group__category__in=categories
    ).select_related("group__category")


class MySessionsView(APIView):
    @extend_schema(
        parameters=[
            OpenApiParameter(
                "when", str, enum=["upcoming", "past"], description="À venir (défaut) ou passées"
            )
        ],
        responses={200: TrainingSessionSerializer(many=True)},
    )
    def get(self, request):
        """Onglet Présences : les séances de mes groupes."""
        sessions = _visible_sessions(request.user)
        now = timezone.now()
        if request.query_params.get("when") == "past":
            sessions = sessions.filter(starts_at__lt=now).order_by("-starts_at")[:30]
        else:
            # À venir, plus celles de la journée déjà commencées (on fait l'appel pendant la séance)
            start_of_day = timezone.localtime(now).replace(
                hour=0, minute=0, second=0, microsecond=0
            )
            sessions = sessions.filter(starts_at__gte=start_of_day).order_by("starts_at")[:30]
        return Response(TrainingSessionSerializer(sessions, many=True).data)


class GroupSessionsView(APIView):
    def _group(self, request, group_id):
        group = get_object_or_404(Conversation, pk=group_id, kind=Conversation.Kind.GROUP)
        if not can_see_sessions(request.user, group):
            raise _not_found()
        return group

    @extend_schema(responses={200: TrainingSessionSerializer(many=True)})
    def get(self, request, group_id):
        group = self._group(request, group_id)
        return Response(
            TrainingSessionSerializer(group.sessions.order_by("-starts_at")[:50], many=True).data
        )

    @extend_schema(request=CreateSessionSerializer, responses={201: TrainingSessionSerializer})
    def post(self, request, group_id):
        group = self._group(request, group_id)
        if not can_manage_sessions(request.user, group):
            raise ApiError(
                "forbidden", "Tu ne peux pas créer de séance pour ce groupe.", status_code=403
            )
        serializer = CreateSessionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        session = attendance.create_session(group, by=request.user, **serializer.validated_data)
        return Response(TrainingSessionSerializer(session).data, status=status.HTTP_201_CREATED)


class SessionDetailView(APIView):
    def _session(self, request, session_id) -> Session:
        session = get_object_or_404(
            Session.objects.select_related("group__category", "season"), pk=session_id
        )
        if not can_see_sessions(request.user, session.group):
            raise _not_found()
        return session

    @extend_schema(responses={200: TrainingSessionDetailSerializer})
    def get(self, request, session_id):
        session = self._session(request, session_id)
        return Response(TrainingSessionDetailSerializer(session, context={"request": request}).data)

    @extend_schema(request=None, responses={204: None})
    def delete(self, request, session_id):
        session = self._session(request, session_id)
        if not can_manage_sessions(request.user, session.group):
            raise ApiError("forbidden", "Tu ne peux pas supprimer cette séance.", status_code=403)
        session.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class AttendanceSheetView(APIView):
    @extend_schema(
        request=AttendanceSheetSerializer,
        responses={200: inline_serializer("SheetSaved", {"saved": serializers.IntegerField()})},
    )
    def put(self, request, session_id):
        """Envoi de toute la feuille d'appel (§10.2)."""
        session = get_object_or_404(
            Session.objects.select_related("group__category", "season"), pk=session_id
        )
        if not can_see_sessions(request.user, session.group):
            raise _not_found()
        if not can_mark(request.user, session.group):
            raise ApiError(
                "forbidden", "Tu ne peux pas faire l'appel pour ce groupe.", status_code=403
            )
        serializer = AttendanceSheetSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        saved = attendance.save_sheet(
            session, serializer.validated_data["entries"], by=request.user
        )
        return Response({"saved": saved})
