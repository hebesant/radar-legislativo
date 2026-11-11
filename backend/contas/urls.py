from django.urls import path

from . import views

urlpatterns = [
    path("token/", views.ObterTokenView.as_view(), name="token-obter"),
    path("token/renovar/", views.RenovarTokenView.as_view(), name="token-renovar"),
    path("eu/", views.UsuarioAtualView.as_view(), name="usuario-atual"),
]
