"""Adresses de l'API des notifications, sous /api/v1/."""

from django.urls import path

from .views.notifications import MarkReadView, NotificationListView

urlpatterns = [
    path("notifications/", NotificationListView.as_view(), name="notifications"),
    path("notifications/read/", MarkReadView.as_view(), name="notifications-read"),
]
