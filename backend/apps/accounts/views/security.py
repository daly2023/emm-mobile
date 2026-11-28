"""Sécurité du compte : changer son mot de passe, supprimer son compte."""

from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from ..serializers.auth import MessageSerializer
from ..serializers.me import ChangePasswordSerializer, DeleteAccountSerializer
from ..services import account
from .helpers import current_device_id


class ChangePasswordView(APIView):
    """Changer son mot de passe : les autres appareils sont déconnectés, celui-ci reste connecté."""

    throttle_scope = "auth_password"

    @extend_schema(request=ChangePasswordSerializer, responses={200: MessageSerializer})
    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        account.change_password(
            request.user,
            serializer.validated_data["current_password"],
            serializer.validated_data["new_password"],
            current_device_id(request),
        )
        return Response(
            {"detail": "Mot de passe changé. Tes autres appareils ont été déconnectés."}
        )


class DeleteAccountView(APIView):
    """Supprimer son compte (exigé par Apple). Le compte est anonymisé, définitivement."""

    throttle_scope = "auth_password"

    @extend_schema(request=DeleteAccountSerializer, responses={204: None})
    def post(self, request):
        serializer = DeleteAccountSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        account.delete_account(request.user, serializer.validated_data["password"])
        return Response(status=status.HTTP_204_NO_CONTENT)
