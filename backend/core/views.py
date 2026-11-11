from django.db import DatabaseError, connection
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .erros import corpo_erro


@extend_schema(
    summary="Verificar disponibilidade",
    description="Confirma que a API responde e consegue consultar o banco.",
    tags=["Sistema"],
    responses={
        200: inline_serializer("Saude", {"status": serializers.CharField()}),
        503: inline_serializer("SaudeIndisponivel", {"erro": serializers.DictField()}),
    },
)
@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
def saude(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except DatabaseError:
        return Response(corpo_erro(503, "Banco de dados indisponível.", codigo="banco_indisponivel"), status=503)
    return Response({"status": "ok"})
