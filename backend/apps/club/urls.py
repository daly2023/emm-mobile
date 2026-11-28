"""Adresses de l'API du club, sous /api/v1/."""

from django.urls import path

from .views.categories import CategoryListView

urlpatterns = [
    path("club/categories/", CategoryListView.as_view(), name="club-categories"),
]
