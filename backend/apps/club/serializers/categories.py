from rest_framework import serializers

from ..models import Category


class ClubCategorySerializer(serializers.ModelSerializer):
    section = serializers.CharField(source="section.code")
    name = serializers.CharField(source="name_fr")

    class Meta:
        model = Category
        fields = ["id", "code", "name", "section", "order", "age_min", "age_max"]
