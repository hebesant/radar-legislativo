import pytest
from django.test import override_settings

pytestmark = pytest.mark.django_db


def test_dados_exigem_autenticacao_por_padrao(cliente):
    resposta = cliente.get("/api/proposicoes/")
    assert resposta.status_code == 401
    assert resposta.json()["erro"]["codigo"] == "nao_autenticado"


@override_settings(API_LEITURA_PUBLICA=True)
def test_leitura_publica_configuravel(cliente):
    assert cliente.get("/api/proposicoes/").status_code == 200


def test_fluxo_jwt_completo(cliente, usuario):
    resposta = cliente.post(
        "/api/auth/token/", {"username": "leitor", "password": "senha-de-teste-123"}, format="json"
    )
    assert resposta.status_code == 200
    tokens = resposta.json()
    assert {"access", "refresh"} <= tokens.keys()

    cliente.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
    assert cliente.get("/api/proposicoes/").status_code == 200
    eu = cliente.get("/api/auth/eu/")
    assert eu.status_code == 200
    assert eu.json()["username"] == "leitor"

    cliente.credentials()
    renovado = cliente.post("/api/auth/token/renovar/", {"refresh": tokens["refresh"]}, format="json")
    assert renovado.status_code == 200
    assert "access" in renovado.json()


def test_credenciais_invalidas(cliente, usuario):
    resposta = cliente.post(
        "/api/auth/token/", {"username": "leitor", "password": "errada"}, format="json"
    )
    assert resposta.status_code == 401
    assert resposta.json()["erro"]["status"] == 401


def test_token_invalido(cliente):
    cliente.credentials(HTTP_AUTHORIZATION="Bearer nao-e-um-token")
    resposta = cliente.get("/api/proposicoes/")
    assert resposta.status_code == 401
    assert resposta.json()["erro"]["codigo"] == "nao_autenticado"


def test_eu_exige_autenticacao(cliente):
    assert cliente.get("/api/auth/eu/").status_code == 401


@pytest.mark.parametrize("metodo", ["post", "put", "patch", "delete"])
def test_api_nao_aceita_escrita(cliente_autenticado, metodo):
    resposta = getattr(cliente_autenticado, metodo)("/api/proposicoes/", {}, format="json")
    assert resposta.status_code == 405
    assert resposta.json()["erro"]["codigo"] == "metodo_nao_permitido"


def test_escrita_recusada_mesmo_sem_autenticacao(cliente):
    assert cliente.post("/api/votacoes/", {}, format="json").status_code == 405
