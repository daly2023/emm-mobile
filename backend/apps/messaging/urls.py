"""Adresses de l'API des groupes, sous /api/v1/."""

from django.urls import path

from .views.chat import ConversationDetailView, ConversationListView, MarkReadView, MessageListView
from .views.groups import (
    AddMemberView,
    AddWholeCategoryView,
    GroupDetailView,
    GroupListView,
    LookupView,
    ManageableCategoriesView,
    RemovePlayerView,
)
from .views.invitations import AcceptInvitationView, DeclineInvitationView, MyInvitationsView

urlpatterns = [
    # Conversations et messages
    path("conversations/", ConversationListView.as_view(), name="conversations"),
    path(
        "conversations/<uuid:conversation_id>/",
        ConversationDetailView.as_view(),
        name="conversation-detail",
    ),
    path(
        "conversations/<uuid:conversation_id>/messages/",
        MessageListView.as_view(),
        name="conversation-messages",
    ),
    path(
        "conversations/<uuid:conversation_id>/read/",
        MarkReadView.as_view(),
        name="conversation-read",
    ),
    # Groupes du coach
    path("groups/", GroupListView.as_view(), name="groups"),
    path("groups/categories/", ManageableCategoriesView.as_view(), name="groups-categories"),
    path("groups/<uuid:group_id>/", GroupDetailView.as_view(), name="group-detail"),
    path("groups/<uuid:group_id>/lookup/", LookupView.as_view(), name="group-lookup"),
    path("groups/<uuid:group_id>/members/", AddMemberView.as_view(), name="group-add-member"),
    path(
        "groups/<uuid:group_id>/members/whole-category/",
        AddWholeCategoryView.as_view(),
        name="group-add-whole-category",
    ),
    path(
        "groups/<uuid:group_id>/players/<str:player_id>/remove/",
        RemovePlayerView.as_view(),
        name="group-remove-player",
    ),
    path("me/group-invitations/", MyInvitationsView.as_view(), name="my-group-invitations"),
    path(
        "group-invitations/<uuid:invitation_id>/accept/",
        AcceptInvitationView.as_view(),
        name="group-invitation-accept",
    ),
    path(
        "group-invitations/<uuid:invitation_id>/decline/",
        DeclineInvitationView.as_view(),
        name="group-invitation-decline",
    ),
]
