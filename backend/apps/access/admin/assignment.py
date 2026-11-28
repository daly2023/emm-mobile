from django.contrib import admin
from unfold.admin import ModelAdmin, TabularInline

from ..models import Assignment, AssignmentOverride


class AssignmentOverrideInline(TabularInline):
    model = AssignmentOverride
    extra = 0
    autocomplete_fields = ("permission",)


@admin.register(Assignment)
class AssignmentAdmin(ModelAdmin):
    list_display = ("user", "role", "section", "category", "season", "valid_from", "valid_to")
    list_filter = ("role", "section", "category", "season")
    search_fields = ("user__first_name", "user__last_name", "user__member_code")
    autocomplete_fields = ("user",)
    inlines = [AssignmentOverrideInline]
