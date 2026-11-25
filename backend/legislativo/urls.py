from django.urls import path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter(trailing_slash=True)
router.include_root_view = False
router.register("legislaturas", views.LegislaturaViewSet, basename="legislatura")
router.register("partidos", views.PartidoViewSet, basename="partido")
router.register("temas", views.TemaViewSet, basename="tema")
router.register("parlamentares", views.ParlamentarViewSet, basename="parlamentar")
router.register("proposicoes", views.ProposicaoViewSet, basename="proposicao")
router.register("votacoes", views.VotacaoViewSet, basename="votacao")

urlpatterns = [
    path("estatisticas/", views.estatisticas, name="estatisticas"),
    *router.urls,
]
