from django.contrib import admin
from unfold.admin import ModelAdmin

from ..models import MediaAsset


@admin.register(MediaAsset)
class MediaAssetAdmin(ModelAdmin):
    list_display = ("key", "bucket", "mime", "size", "status", "owner", "created_at")
    list_filter = ("bucket", "status")
    search_fields = ("key",)
