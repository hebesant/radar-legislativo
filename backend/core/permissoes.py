from django.conf import settings
from rest_framework.exceptions import MethodNotAllowed
from rest_framework.permissions import SAFE_METHODS, BasePermission


class LeituraLegislativa(BasePermission):
    """Permite somente métodos de leitura.

    Exige usuário autenticado, exceto quando API_LEITURA_PUBLICA=true.
    A escrita nunca é permitida: as tabelas legislativas pertencem ao data-api.
    """

    message = "Autenticação necessária para consultar os dados."

    def has_permission(self, request, view) -> bool:
        if request.method not in SAFE_METHODS:
            # Responde 405 mesmo sem autenticação: a API não aceita escrita.
            raise MethodNotAllowed(request.method)
        if getattr(settings, "API_LEITURA_PUBLICA", False):
            return True
        return bool(request.user and request.user.is_authenticated)
