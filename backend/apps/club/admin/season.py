from django.contrib import admin
from unfold.admin import ModelAdmin

from ..models import Season


@admin.register(Season)
class SeasonAdmin(ModelAdmin):
    list_display = ("name", "start_date", "end_date", "status")
    list_filter = ("status",)
    search_fields = ("name",)
