"""Sections, avec leurs catégories sur la même page."""

from django.contrib import admin
from unfold.admin import ModelAdmin, TabularInline

from ..models import Category, Section


class CategoryInline(TabularInline):
    model = Category
    extra = 0
    fields = ("order", "code", "name_fr", "name_ar", "age_min", "age_max", "is_active")


@admin.register(Section)
class SectionAdmin(ModelAdmin):
    list_display = ("name_fr", "code", "order")
    inlines = [CategoryInline]


@admin.register(Category)
class CategoryAdmin(ModelAdmin):
    list_display = ("name_fr", "code", "section", "order", "age_min", "age_max", "is_active")
    list_filter = ("section", "is_active")
    search_fields = ("name_fr", "code")
