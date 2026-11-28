from django.contrib import admin
from unfold.admin import ModelAdmin

from ..models import Permission


@admin.register(Permission)
class PermissionAdmin(ModelAdmin):
    list_display = ("code", "name_fr", "feature", "level")
    list_filter = ("level", "feature")
    search_fields = ("code", "name_fr")

    # Le catalogue vient du code (§5.8) : on ne crée ni ne supprime de permission à la main.
    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
