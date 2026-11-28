"""Mon compte (écran 33) : profil, e-mail, téléphone, appareils connectés."""

from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from ..models import Device
from ..serializers.auth import MessageSerializer
from ..serializers.me import CodeSerializer, DeviceSerializer, MeSerializer, MeUpdateSerializer
from ..services import account
from ..services.tokens import revoke_device
from .helpers import current_device_id


class MeView(APIView):
    @extend_schema(responses={200: MeSerializer})
    def get(self, request):
        return Response(MeSerializer(request.user).data)

    @extend_schema(request=MeUpdateSerializer, responses={200: MeSerializer})
    def patch(self, request):
        """Ajouter ou modifier son e-mail / téléphone (redeviennent « non vérifiés »)."""
        serializer = MeUpdateSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        user = account.update_contact(request.user, **serializer.validated_data)
        return Response(MeSerializer(user).data)


class EmailSendCodeView(APIView):
    """Écran 30 : envoie un code pour vérifier son e-mail."""

    throttle_scope = "auth_password"

    @extend_schema(request=None, responses={200: MessageSerializer})
    def post(self, request):
        account.send_email_verification(request.user)
        return Response(
            {"detail": f"Code envoyé à {request.user.email}. Il est valable 10 minutes."}
        )


class EmailVerifyView(APIView):
    @extend_schema(request=CodeSerializer, responses={200: MeSerializer})
    def post(self, request):
        serializer = CodeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = account.confirm_email(request.user, serializer.validated_data["code"])
        return Response(MeSerializer(user).data)


class DeviceListView(APIView):
    @extend_schema(responses={200: DeviceSerializer(many=True)})
    def get(self, request):
        devices = request.user.devices.filter(revoked_at__isnull=True).order_by("-last_seen_at")
        context = {"current_device_id": current_device_id(request)}
        return Response(DeviceSerializer(devices, many=True, context=context).data)


class DeviceRevokeView(APIView):
    """Déconnecter un appareil à distance (téléphone perdu, ancien téléphone)."""

    @extend_schema(request=None, responses={204: None})
    def post(self, request, device_id):
        device = get_object_or_404(Device, pk=device_id, user=request.user)
        revoke_device(device)
        return Response(status=status.HTTP_204_NO_CONTENT)


class DeviceRevokeOthersView(APIView):
    """Déconnecter tous les appareils sauf celui-ci."""

    @extend_schema(request=None, responses={200: MessageSerializer})
    def post(self, request):
        count = account.revoke_other_devices(request.user, current_device_id(request))
        return Response({"detail": f"{count} appareil(s) déconnecté(s)."})
