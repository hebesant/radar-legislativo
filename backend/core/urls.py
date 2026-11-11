from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularRedocView, SpectacularSwaggerView

from .views import saude

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/saude/", saude, name="saude"),
    path("api/auth/", include("contas.urls")),
    path("api/", include("legislativo.urls")),
    # Documentação OpenAPI
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
]

handler404 = "core.erros.erro_404"
handler500 = "core.erros.erro_500"
