"""Adresses de l'API des membres, sous /api/v1/."""

from django.urls import path

from .views.validations import (
    AcceptPendingRequestView,
    ConfirmExitView,
    PendingRequestListView,
    PlayerExitListView,
    RejectPendingRequestView,
    RestorePlayerView,
)

urlpatterns = [
    # Écran Validations de l'admin
    path("admin/player-exits/", PlayerExitListView.as_view(), name="admin-player-exits"),
    path(
        "admin/player-exits/<uuid:registration_id>/confirm/",
        ConfirmExitView.as_view(),
        name="admin-player-exit-confirm",
    ),
    path(
        "admin/player-exits/<uuid:registration_id>/restore/",
        RestorePlayerView.as_view(),
        name="admin-player-exit-restore",
    ),
    path("admin/player-requests/", PendingRequestListView.as_view(), name="admin-player-requests"),
    path(
        "admin/player-requests/<uuid:request_id>/accept/",
        AcceptPendingRequestView.as_view(),
        name="admin-player-request-accept",
    ),
    path(
        "admin/player-requests/<uuid:request_id>/reject/",
        RejectPendingRequestView.as_view(),
        name="admin-player-request-reject",
    ),
]
