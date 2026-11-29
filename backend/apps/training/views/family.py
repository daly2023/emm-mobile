"""Séances et présences vues par le joueur et ses parents (« Mes groupes »)."""

from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common.api.errors import ApiError
from apps.messaging.models import Conversation
from apps.messaging.services.access import can_view

from ..serializers.family import FamilyViewSerializer
from ..services.family import family_view


class MyGroupAttendanceView(APIView):
    @extend_schema(responses={200: FamilyViewSerializer})
    def get(self, request, group_id):
        """Prochaines séances du groupe, et les présences de mes joueurs (moi ou mes enfants)."""
        group = get_object_or_404(Conversation, pk=group_id, kind=Conversation.Kind.GROUP)
        if not can_view(request.user, group):
            raise ApiError("not_found", "Groupe introuvable.", status_code=404)
        return Response(FamilyViewSerializer(family_view(group, request.user)).data)
