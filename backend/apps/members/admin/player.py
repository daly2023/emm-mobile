"""Joueurs, avec leurs inscriptions de saison et leurs parents sur la même page."""

from django.contrib import admin
from unfold.admin import ModelAdmin, TabularInline

from ..models import ParentLink, Player, PlayerSeason


class PlayerSeasonInline(TabularInline):
    model = PlayerSeason
    extra = 0
    fields = ("season", "category", "status", "licence_number", "joined_at", "left_at")


class ParentLinkInline(TabularInline):
    model = ParentLink
    fk_name = "player"
    extra = 0
    fields = ("parent", "relation", "status", "reviewed_by", "reviewed_at")
    readonly_fields = ("reviewed_by", "reviewed_at")
    autocomplete_fields = ("parent",)


@admin.register(Player)
class PlayerAdmin(ModelAdmin):
    list_display = ("player_id", "last_name", "first_name", "section", "birth_date", "member_code")
    list_filter = ("section", "status")
    search_fields = ("player_id", "first_name", "last_name", "member_code")
    readonly_fields = ("player_id", "member_code")
    autocomplete_fields = ("user",)
    inlines = [PlayerSeasonInline, ParentLinkInline]


@admin.register(PlayerSeason)
class PlayerSeasonAdmin(ModelAdmin):
    list_display = ("player", "season", "category", "status", "joined_at")
    list_filter = ("season", "category__section", "category", "status")
    search_fields = ("player__first_name", "player__last_name", "player__player_id")
