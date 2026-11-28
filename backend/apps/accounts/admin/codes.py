"""Codes de vérification et de récupération : consultation seulement (les codes eux-mêmes
ne sont jamais visibles, seule leur empreinte est gardée)."""

from django.contrib import admin
from unfold.admin import ModelAdmin

from ..models import RecoveryCode, VerificationCode


@admin.register(VerificationCode)
class VerificationCodeAdmin(ModelAdmin):
    list_display = ("user", "channel", "purpose", "expires_at", "attempts", "used_at")
    list_filter = ("channel", "purpose")
    readonly_fields = ("user", "channel", "purpose", "expires_at", "attempts", "used_at")

    def has_add_permission(self, request):
        return False


@admin.register(RecoveryCode)
class RecoveryCodeAdmin(ModelAdmin):
    list_display = ("user", "created_by", "expires_at", "used_at")
    readonly_fields = ("user", "created_by", "expires_at", "used_at")

    def has_add_permission(self, request):
        return False
