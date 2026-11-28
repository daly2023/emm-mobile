from django.contrib import admin
from unfold.admin import ModelAdmin

from ..models import Feature


@admin.register(Feature)
class FeatureAdmin(ModelAdmin):
    list_display = ("name_fr", "code", "enabled", "min_app_version")
    list_editable = ("enabled",)
    search_fields = ("name_fr", "code")
