"""Mot de passe oublié (écrans 32 bis et 31)."""

from drf_spectacular.utils import extend_schema
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from ..serializers.auth import ForgotPasswordSerializer, MessageSerializer, ResetPasswordSerializer
from ..services import password_reset


class ForgotPasswordView(APIView):
    """Envoie un code par e-mail. Réponse identique que le compte existe ou non."""

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_scope = "auth_password"

    @extend_schema(request=ForgotPasswordSerializer, responses={200: MessageSerializer})
    def post(self, request):
        serializer = ForgotPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        message = password_reset.request_reset(serializer.validated_data["identifier"])
        return Response({"detail": message})


class ResetPasswordView(APIView):
    """Vérifie le code et enregistre le nouveau mot de passe. Déconnecte tous les appareils."""

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_scope = "auth_password"

    @extend_schema(request=ResetPasswordSerializer, responses={200: MessageSerializer})
    def post(self, request):
        serializer = ResetPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        password_reset.confirm_reset(**serializer.validated_data)
        return Response(
            {"detail": "Mot de passe changé. Connecte-toi avec ton nouveau mot de passe."}
        )
