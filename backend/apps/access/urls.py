"""Adresses de l'API des droits, sous /api/v1/."""

from django.urls import path

from .views.capabilities import CapabilitiesView

urlpatterns = [
    path("me/capabilities/", CapabilitiesView.as_view(), name="me-capabilities"),
]
