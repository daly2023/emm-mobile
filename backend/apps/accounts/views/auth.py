"""Inscription, connexion, renouvellement des tokens, déconnexion."""

from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from ..serializers.auth import (
    LoginSerializer,
    RefreshSerializer,
    RegisterSerializer,
    TokensSerializer,
)
from ..serializers.me import MeSerializer
from ..services import login, tokens
from ..services.registration import register_supporter
from .helpers import client_ip

SessionSerializer = inline_serializer(
    "Session", {"user": MeSerializer(), "tokens": TokensSerializer()}
)


def _session_response(user, session, http_status=status.HTTP_200_OK) -> Response:
    return Response(
        {
            "user": MeSerializer(user).data,
            "tokens": {"access": session["access"], "refresh": session["refresh"]},
        },
        status=http_status,
    )


class RegisterView(APIView):
    """Écran 03 : créer un compte supporter. Le compte est actif tout de suite."""

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_scope = "auth_register"

    @extend_schema(request=RegisterSerializer, responses={201: SessionSerializer})
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        device = data.pop("device")
        data.pop("accept_terms")
        is_player = data.pop("is_player", False)
        section = data.pop("player_section", None)

        user = register_supporter(player_section=section if is_player else None, **data)
        session = tokens.open_session(user, ip=client_ip(request), **device)
        return _session_response(user, session, status.HTTP_201_CREATED)


class LoginView(APIView):
    """Écran 32 : connexion avec l'identifiant, le téléphone ou l'e-mail vérifié."""

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_scope = "auth_login"

    @extend_schema(request=LoginSerializer, responses={200: SessionSerializer})
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        ip = client_ip(request)
        user = login.authenticate(
            serializer.validated_data["identifier"], serializer.validated_data["password"], ip
        )
        session = tokens.open_session(user, ip=ip, **serializer.validated_data["device"])
        return _session_response(user, session)


class RefreshView(APIView):
    """Nouveau couple de tokens. L'ancien refresh devient inutilisable."""

    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(request=RefreshSerializer, responses={200: TokensSerializer})
    def post(self, request):
        serializer = RefreshSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(tokens.rotate(serializer.validated_data["refresh"], client_ip(request)))


class LogoutView(APIView):
    """Déconnexion de cet appareil : ses tokens ne servent plus."""

    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        request=RefreshSerializer,
        responses={204: None},
    )
    def post(self, request):
        serializer = RefreshSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        tokens.close_session(serializer.validated_data["refresh"])
        return Response(status=status.HTTP_204_NO_CONTENT)
