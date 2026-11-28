"""Propositions reçues par un supporter : « Le coach veut t'ajouter comme joueur »."""

from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView

from ..models import GroupInvitation
from ..serializers.groups import MyInvitationSerializer
from ..services import membership


class MyInvitationsView(APIView):
    @extend_schema(responses={200: MyInvitationSerializer(many=True)})
    def get(self, request):
        invitations = request.user.group_invitations.filter(status="pending").select_related(
            "conversation__category", "conversation__section", "invited_by"
        )
        return Response(MyInvitationSerializer(invitations, many=True).data)


class AcceptInvitationView(APIView):
    @extend_schema(
        request=None,
        responses={
            200: inline_serializer(
                "Accepted",
                {"player_id": serializers.CharField(), "group_id": serializers.UUIDField()},
            )
        },
    )
    def post(self, request, invitation_id):
        invitation = get_object_or_404(GroupInvitation, pk=invitation_id, user=request.user)
        player = membership.accept_invitation(invitation, request.user)
        return Response({"player_id": player.player_id, "group_id": invitation.conversation_id})


class DeclineInvitationView(APIView):
    @extend_schema(request=None, responses={204: None})
    def post(self, request, invitation_id):
        invitation = get_object_or_404(GroupInvitation, pk=invitation_id, user=request.user)
        membership.decline_invitation(invitation, request.user)
        return Response(status=status.HTTP_204_NO_CONTENT)
