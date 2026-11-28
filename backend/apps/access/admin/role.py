from django.contrib import admin
from unfold.admin import ModelAdmin, TabularInline

from ..models import Role, RoleChangeLog, RolePermission


class RolePermissionInline(TabularInline):
    model = RolePermission
    extra = 0
    autocomplete_fields = ("permission",)


@admin.register(Role)
class RoleAdmin(ModelAdmin):
    list_display = ("name_fr", "code", "scope_type", "is_system", "is_active")
    list_filter = ("scope_type", "is_system", "is_active")
    search_fields = ("name_fr", "code")
    inlines = [RolePermissionInline]

    def has_delete_permission(self, request, obj=None):
        # Un rôle système ou utilisé ne se supprime pas : on le désactive (case « actif »).
        if obj and (obj.is_system or obj.assignments.exists()):
            return False
        return super().has_delete_permission(request, obj)

    def get_actions(self, request):
        # Pas de suppression en masse depuis la liste : elle mélangerait rôles système et
        # rôles libres, avec un message confus. Un rôle libre inutilisé se supprime depuis
        # sa fiche.
        actions = super().get_actions(request)
        actions.pop("delete_selected", None)
        return actions


@admin.register(RoleChangeLog)
class RoleChangeLogAdmin(ModelAdmin):
    list_display = ("role", "changed_by", "at")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
