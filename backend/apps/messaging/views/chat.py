"""Conversations et messages (groupes de catégorie, Administration ↔ staff)."""

from django.shortcuts import get_object_or_404
from django.utils.dateparse import parse_datetime
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common.api.errors import ApiError

from ..models import Conversation
from ..serializers.chat import ChatMessageSerializer, ConversationSerializer, SendMessageSerializer
from ..services import chat


def _conversation_for(request, conversation_id) -> Conversation:
    conversation = get_object_or_404(Conversation, pk=conversation_id)
    if not chat.can_read(request.user, conversation):
        raise ApiError("not_found", "Conversation introuvable.", status_code=404)
    return conversation


class ConversationListView(APIView):
    @extend_schema(responses={200: ConversationSerializer(many=True)})
    def get(self, request):
        conversations = chat.conversations_for(request.user)
        return Response(
            ConversationSerializer(conversations, many=True, context={"request": request}).data
        )


class ConversationDetailView(APIView):
    @extend_schema(responses={200: ConversationSerializer})
    def get(self, request, conversation_id):
        conversation = _conversation_for(request, conversation_id)
        return Response(ConversationSerializer(conversation, context={"request": request}).data)


class MessageListView(APIView):
    @extend_schema(
        parameters=[
            OpenApiParameter(
                "after", str, description="Seulement les messages après cette date (mise à jour)"
            ),
            OpenApiParameter(
                "before", str, description="Les messages plus anciens (remonter l'historique)"
            ),
        ],
        responses={200: ChatMessageSerializer(many=True)},
    )
    def get(self, request, conversation_id):
        conversation = _conversation_for(request, conversation_id)
        after = parse_datetime(request.query_params.get("after", "") or "")
        before = parse_datetime(request.query_params.get("before", "") or "")
        messages = chat.list_messages(conversation, after=after, before=before)
        return Response(
            ChatMessageSerializer(messages, many=True, context={"request": request}).data
        )

    @extend_schema(request=SendMessageSerializer, responses={201: ChatMessageSerializer})
    def post(self, request, conversation_id):
        conversation = _conversation_for(request, conversation_id)
        serializer = SendMessageSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        message = chat.send(request.user, conversation, serializer.validated_data["body"])
        return Response(
            ChatMessageSerializer(message, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )


class MarkReadView(APIView):
    @extend_schema(request=None, responses={204: None})
    def post(self, request, conversation_id):
        chat.mark_read(request.user, _conversation_for(request, conversation_id))
        return Response(status=status.HTTP_204_NO_CONTENT)
