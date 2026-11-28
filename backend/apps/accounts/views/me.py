"""Mon compte (écran 33) : profil et appareils connectés."""

from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from ..models import Device
from ..serializers.me import DeviceSerializer, MeSerializer
from ..services.tokens import revoke_device
from .helpers import current_device_id


class MeView(APIView):
    @extend_schema(responses={200: MeSerializer})
    def get(self, request):
        return Response(MeSerializer(request.user).data)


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
