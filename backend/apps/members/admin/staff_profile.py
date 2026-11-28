from django.contrib import admin
from unfold.admin import ModelAdmin

from ..models import StaffProfile


@admin.register(StaffProfile)
class StaffProfileAdmin(ModelAdmin):
    list_display = ("user", "title")
    search_fields = ("user__first_name", "user__last_name", "title")
    autocomplete_fields = ("user",)
