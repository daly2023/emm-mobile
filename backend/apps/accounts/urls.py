"""Adresses de l'API des comptes, sous /api/v1/."""

from django.urls import path

from .views.auth import LoginView, LogoutView, RefreshView, RegisterView
from .views.me import DeviceListView, DeviceRevokeView, MeView

urlpatterns = [
    path("auth/register/", RegisterView.as_view(), name="auth-register"),
    path("auth/login/", LoginView.as_view(), name="auth-login"),
    path("auth/refresh/", RefreshView.as_view(), name="auth-refresh"),
    path("auth/logout/", LogoutView.as_view(), name="auth-logout"),
    path("me/", MeView.as_view(), name="me"),
    path("me/devices/", DeviceListView.as_view(), name="me-devices"),
    path(
        "me/devices/<uuid:device_id>/revoke/",
        DeviceRevokeView.as_view(),
        name="me-device-revoke",
    ),
]
