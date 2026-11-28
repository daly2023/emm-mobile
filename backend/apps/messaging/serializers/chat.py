"""Conversations et messages."""

from rest_framework import serializers

from ..models import Conversation, Message
from ..services import chat


class SenderSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    name = serializers.CharField(source="get_full_name")


class ChatMessageSerializer(serializers.ModelSerializer):
    sender = SenderSerializer(allow_null=True)
    is_mine = serializers.SerializerMethodField()

    class Meta:
        model = Message
        fields = ["id", "kind", "body", "sender", "is_mine", "is_important", "created_at"]

    def get_is_mine(self, message) -> bool:
        return message.sender_id == self.context["request"].user.pk


class LastMessageSerializer(serializers.ModelSerializer):
    sender_name = serializers.SerializerMethodField()

    class Meta:
        model = Message
        fields = ["body", "sender_name", "created_at"]

    def get_sender_name(self, message) -> str | None:
        return message.sender.get_full_name() if message.sender else None


class ConversationSerializer(serializers.ModelSerializer):
    subtitle = serializers.SerializerMethodField()
    last_message = serializers.SerializerMethodField()
    unread = serializers.SerializerMethodField()
    can_post = serializers.SerializerMethodField()

    class Meta:
        model = Conversation
        fields = ["id", "kind", "title", "subtitle", "last_message", "unread", "can_post"]

    def _user(self):
        return self.context["request"].user

    def get_subtitle(self, conversation) -> str:
        return chat.subtitle_for(self._user(), conversation)

    def get_last_message(self, conversation) -> dict | None:
        message = chat.last_message(conversation)
        return LastMessageSerializer(message).data if message else None

    def get_unread(self, conversation) -> int:
        return chat.unread_count(self._user(), conversation)

    def get_can_post(self, conversation) -> bool:
        return chat.can_post(self._user(), conversation)


class SendMessageSerializer(serializers.Serializer):
    body = serializers.CharField(max_length=4000)
