from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from ..serializers.capabilities import CapabilitiesSerializer
from ..services import capabilities_for


class CapabilitiesView(APIView):
    """Ce que la personne connectée peut voir dans l'app (onglets, boutons). §5.6"""

    @extend_schema(responses={200: CapabilitiesSerializer})
    def get(self, request):
        return Response(capabilities_for(request.user))
