"""Mes notifications (Accueil, écran 18)."""

from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from ..models import Notification
from ..serializers.notifications import (
    MarkReadSerializer,
    NotificationListSerializer,
    NotificationSerializer,
)
from ..services.notify import mark_read, unread_count

PAGE = 50


class NotificationListView(APIView):
    @extend_schema(responses={200: NotificationListSerializer})
    def get(self, request):
        """Mes notifications, la plus récente en premier, et le nombre de non lues."""
        items = Notification.objects.filter(user=request.user).order_by("-sent_at")[:PAGE]
        return Response(
            {
                "unread": unread_count(request.user),
                "results": NotificationSerializer(items, many=True).data,
            }
        )


class MarkReadView(APIView):
    @extend_schema(
        request=MarkReadSerializer,
        responses={
            200: inline_serializer("NotificationsRead", {"unread": serializers.IntegerField()})
        },
    )
    def post(self, request):
        serializer = MarkReadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        mark_read(request.user, serializer.validated_data.get("ids"))
        return Response({"unread": unread_count(request.user)})
