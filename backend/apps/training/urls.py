"""Adresses de l'API des séances et présences, sous /api/v1/."""

from django.urls import path

from .views.sessions import (
    AttendanceSheetView,
    GroupSessionsView,
    MySessionsView,
    SessionDetailView,
)

urlpatterns = [
    path("sessions/", MySessionsView.as_view(), name="my-sessions"),
    path("groups/<uuid:group_id>/sessions/", GroupSessionsView.as_view(), name="group-sessions"),
    path("sessions/<uuid:session_id>/", SessionDetailView.as_view(), name="session-detail"),
    path(
        "sessions/<uuid:session_id>/attendance/",
        AttendanceSheetView.as_view(),
        name="session-attendance",
    ),
]
