"""Groupes, avec leurs joueurs et participants. Les messages privés ne sont jamais
affichés ici : l'admin ne lit pas les conversations (§4.6.3)."""

from django.contrib import admin
from unfold.admin import ModelAdmin, TabularInline

from ..models import Conversation, GroupPlayer, Participant


class GroupPlayerInline(TabularInline):
    model = GroupPlayer
    extra = 0
    fields = ("player", "is_upgraded", "added_by", "created_at", "left_at", "removed_by")
    readonly_fields = fields
    can_delete = False


class ParticipantInline(TabularInline):
    model = Participant
    extra = 0
    fields = ("user", "member_role", "player", "created_at", "left_at")
    readonly_fields = fields
    can_delete = False


@admin.register(Conversation)
class ConversationAdmin(ModelAdmin):
    list_display = ("title", "kind", "category", "season", "status", "created_by")
    list_filter = ("kind", "status", "season", "section", "category")
    search_fields = ("title",)
    readonly_fields = ("created_by",)
    inlines = [GroupPlayerInline, ParticipantInline]
