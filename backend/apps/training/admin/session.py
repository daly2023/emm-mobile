from django.contrib import admin
from unfold.admin import ModelAdmin, TabularInline

from ..models import Attendance, Session


class AttendanceInline(TabularInline):
    model = Attendance
    extra = 0
    fields = ("player", "status", "justified", "note", "marked_by", "marked_at")
    readonly_fields = ("marked_by", "marked_at")


@admin.register(Session)
class SessionAdmin(ModelAdmin):
    list_display = ("starts_at", "type", "group", "location", "season")
    list_filter = ("type", "season", "group__category")
    search_fields = ("group__title", "location")
    inlines = [AttendanceInline]
