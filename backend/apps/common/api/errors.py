"""Erreur métier avec un code stable que l'app peut reconnaître (ex. "account_locked")."""

from rest_framework import exceptions, status


class ApiError(exceptions.APIException):
    status_code = status.HTTP_400_BAD_REQUEST

    def __init__(self, code: str, message: str, status_code: int | None = None):
        super().__init__(detail=message, code=code)
        self.error_code = code
        if status_code:
            self.status_code = status_code
