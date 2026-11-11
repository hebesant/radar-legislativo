from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .serializers import UsuarioSerializer


@extend_schema_view(
    post=extend_schema(
        summary="Obter tokens",
        description="Recebe usuário e senha e devolve os tokens JWT `access` e `refresh`.",
        tags=["Autenticação"],
    )
)
class ObterTokenView(TokenObtainPairView):
    pass


@extend_schema_view(
    post=extend_schema(
        summary="Renovar token de acesso",
        description="Recebe o `refresh` e devolve um novo `access`.",
        tags=["Autenticação"],
    )
)
class RenovarTokenView(TokenRefreshView):
    pass


class UsuarioAtualView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(summary="Usuário autenticado", tags=["Autenticação"], responses=UsuarioSerializer)
    def get(self, request):
        return Response(UsuarioSerializer(request.user).data)
