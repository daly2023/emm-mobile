from django.contrib import admin
from unfold.admin import ModelAdmin

from ..models import Notification


@admin.register(Notification)
class NotificationAdmin(ModelAdmin):
    list_display = ("sent_at", "user", "kind", "title", "read_at")
    list_filter = ("kind",)
    search_fields = ("user__username", "title", "body")
    readonly_fields = ("sent_at", "read_at")
