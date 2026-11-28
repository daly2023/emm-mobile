from django.contrib import admin
from unfold.admin import ModelAdmin

from ..models import LoginAttempt


@admin.register(LoginAttempt)
class LoginAttemptAdmin(ModelAdmin):
    list_display = ("identifier", "ip", "success", "at")
    list_filter = ("success",)
    search_fields = ("identifier", "ip")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
