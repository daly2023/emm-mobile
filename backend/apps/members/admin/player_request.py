"""Demandes de joueur. L'acceptation passe normalement par le groupe du coach (étape 2) ;
ici on consulte, et l'admin traitera les demandes restantes."""

from django.contrib import admin
from unfold.admin import ModelAdmin

from ..models import PlayerRequest


@admin.register(PlayerRequest)
class PlayerRequestAdmin(ModelAdmin):
    list_display = (
        "last_name",
        "first_name",
        "code",
        "for_self",
        "section",
        "requested_by",
        "status",
        "created_at",
    )
    list_filter = ("status", "for_self", "section")
    search_fields = ("first_name", "last_name", "code", "requested_by__last_name")
    readonly_fields = ("code", "decided_by", "decided_via", "decided_at", "player")
    autocomplete_fields = ("requested_by",)
