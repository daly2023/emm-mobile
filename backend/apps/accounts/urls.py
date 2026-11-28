"""Adresses de l'API des comptes, sous /api/v1/."""

from django.urls import path

from .views.auth import LoginView, LogoutView, RefreshView, RegisterView
from .views.me import (
    DeviceListView,
    DeviceRevokeOthersView,
    DeviceRevokeView,
    EmailSendCodeView,
    EmailVerifyView,
    MeView,
)
from .views.password import ForgotPasswordView, ResetPasswordView
from .views.security import ChangePasswordView, DeleteAccountView

urlpatterns = [
    # Connexion
    path("auth/register/", RegisterView.as_view(), name="auth-register"),
    path("auth/login/", LoginView.as_view(), name="auth-login"),
    path("auth/refresh/", RefreshView.as_view(), name="auth-refresh"),
    path("auth/logout/", LogoutView.as_view(), name="auth-logout"),
    path("auth/password/forgot/", ForgotPasswordView.as_view(), name="auth-password-forgot"),
    path("auth/password/reset/", ResetPasswordView.as_view(), name="auth-password-reset"),
    # Mon compte
    path("me/", MeView.as_view(), name="me"),
    path("me/email/send-code/", EmailSendCodeView.as_view(), name="me-email-send-code"),
    path("me/email/verify/", EmailVerifyView.as_view(), name="me-email-verify"),
    path("me/password/", ChangePasswordView.as_view(), name="me-password"),
    path("me/delete/", DeleteAccountView.as_view(), name="me-delete"),
    path("me/devices/", DeviceListView.as_view(), name="me-devices"),
    path(
        "me/devices/revoke-others/",
        DeviceRevokeOthersView.as_view(),
        name="me-devices-revoke-others",
    ),
    path(
        "me/devices/<uuid:device_id>/revoke/",
        DeviceRevokeView.as_view(),
        name="me-device-revoke",
    ),
]
