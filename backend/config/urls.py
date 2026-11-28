from django.contrib import admin
from django.urls import path

# Lot 1 : uniquement l'administration. L'API /api/v1/ arrive à l'étape 1.
urlpatterns = [
    path("admin/", admin.site.urls),
]
