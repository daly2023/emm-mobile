from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from ..models import Category
from ..serializers.categories import ClubCategorySerializer


class CategoryListView(APIView):
    """Catégories actives, du plus jeune au plus âgé (ex. pour accepter une demande)."""

    @extend_schema(
        parameters=[OpenApiParameter("section", str, description="FB ou HB")],
        responses={200: ClubCategorySerializer(many=True)},
    )
    def get(self, request):
        categories = Category.objects.filter(is_active=True).select_related("section")
        section = request.query_params.get("section")
        if section:
            categories = categories.filter(section__code=section)
        return Response(
            ClubCategorySerializer(categories.order_by("section__order", "order"), many=True).data
        )
