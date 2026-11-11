"""Formato único de erro da API.

Toda resposta de erro segue:

    {"erro": {"status": 404, "codigo": "nao_encontrado",
              "mensagem": "...", "detalhes": {...} | null}}
"""

import logging

from django.http import JsonResponse
from rest_framework import exceptions, status
from rest_framework.views import exception_handler

logger = logging.getLogger(__name__)

CODIGOS = {
    status.HTTP_400_BAD_REQUEST: "requisicao_invalida",
    status.HTTP_401_UNAUTHORIZED: "nao_autenticado",
    status.HTTP_403_FORBIDDEN: "acesso_negado",
    status.HTTP_404_NOT_FOUND: "nao_encontrado",
    status.HTTP_405_METHOD_NOT_ALLOWED: "metodo_nao_permitido",
    status.HTTP_406_NOT_ACCEPTABLE: "formato_nao_aceito",
    status.HTTP_429_TOO_MANY_REQUESTS: "limite_excedido",
    status.HTTP_500_INTERNAL_SERVER_ERROR: "erro_interno",
}


def corpo_erro(status_http: int, mensagem: str, detalhes=None, codigo: str | None = None) -> dict:
    return {
        "erro": {
            "status": status_http,
            "codigo": codigo or CODIGOS.get(status_http, "erro"),
            "mensagem": mensagem,
            "detalhes": detalhes,
        }
    }


def tratador_de_excecoes(exc, context):
    resposta = exception_handler(exc, context)
    if resposta is None:
        # Exceção não tratada pelo DRF: registra e devolve 500 sem expor detalhes.
        logger.exception("Erro não tratado na API", exc_info=exc)
        return JsonResponse(
            corpo_erro(500, "Erro interno do servidor."),
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    if isinstance(exc, exceptions.ValidationError):
        mensagem = "Parâmetros inválidos."
        detalhes = resposta.data
    else:
        dados = resposta.data
        if isinstance(dados, dict) and "detail" in dados:
            mensagem = str(dados["detail"])
            extras = {k: v for k, v in dados.items() if k != "detail"}
            detalhes = extras or None
        else:
            mensagem = str(dados)
            detalhes = None

    resposta.data = corpo_erro(resposta.status_code, mensagem, detalhes)
    return resposta


def erro_404(request, exception=None):
    return JsonResponse(corpo_erro(404, "Recurso não encontrado."), status=404)


def erro_500(request):
    return JsonResponse(corpo_erro(500, "Erro interno do servidor."), status=500)
