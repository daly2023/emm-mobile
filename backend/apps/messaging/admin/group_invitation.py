from django.contrib import admin
from unfold.admin import ModelAdmin

from ..models import GroupInvitation


@admin.register(GroupInvitation)
class GroupInvitationAdmin(ModelAdmin):
    list_display = ("user", "conversation", "invited_by", "status", "created_at", "decided_at")
    list_filter = ("status",)
    search_fields = ("user__first_name", "user__last_name", "user__member_code")

    def has_add_permission(self, request):
        return False
