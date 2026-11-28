"""Format d'erreur unique pour toute l'API (§10.1) :

    {"code": "invalid", "message": "Texte lisible", "fields": {"phone": ["…"]}}

L'app affiche `message`, et met `fields` sous les champs concernés.
"""

from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import exceptions
from rest_framework.response import Response

from .errors import ApiError


def _first_message(fields: dict) -> str:
    for messages in fields.values():
        if isinstance(messages, list) and messages:
            return str(messages[0])
        if isinstance(messages, str):
            return messages
    return "Certaines informations sont invalides."


def emm_exception_handler(exc, context):
    # Import ici : rest_framework.views charge les réglages de DRF au démarrage.
    from rest_framework.views import exception_handler

    # Les erreurs de validation des modèles deviennent des erreurs 400 normales
    if isinstance(exc, DjangoValidationError):
        if hasattr(exc, "error_dict"):
            exc = exceptions.ValidationError(exc.message_dict)
        else:
            exc = exceptions.ValidationError({"non_field_errors": exc.messages})

    response = exception_handler(exc, context)
    if response is None:
        return None

    if isinstance(exc, ApiError):
        body = {"code": exc.error_code, "message": str(exc.detail), "fields": {}}
    elif isinstance(exc, exceptions.ValidationError):
        data = response.data
        fields = data if isinstance(data, dict) else {"non_field_errors": data}
        body = {"code": "invalid", "message": _first_message(fields), "fields": fields}
    else:
        detail = response.data.get("detail", "") if isinstance(response.data, dict) else ""
        codes = exc.get_codes() if hasattr(exc, "get_codes") else None
        code = codes if isinstance(codes, str) else getattr(exc, "default_code", "error")
        body = {"code": code, "message": str(detail), "fields": {}}

    return Response(body, status=response.status_code, headers=response.headers)
