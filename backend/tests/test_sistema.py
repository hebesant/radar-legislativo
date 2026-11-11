import pytest

pytestmark = pytest.mark.django_db


def test_saude_publica(cliente):
    resposta = cliente.get("/api/saude/")
    assert resposta.status_code == 200
    assert resposta.json() == {"status": "ok"}


def test_schema_openapi_publico(cliente):
    resposta = cliente.get("/api/schema/", HTTP_ACCEPT="application/vnd.oai.openapi+json")
    assert resposta.status_code == 200
    schema = resposta.json()
    assert schema["info"]["title"] == "Radar Legislativo — API"
    assert "/api/votacoes/{id}/votos/" in schema["paths"]
    assert "/api/auth/token/" in schema["paths"]


def test_swagger_ui_disponivel(cliente):
    assert cliente.get("/api/docs/").status_code == 200


def test_rota_inexistente_retorna_json(cliente):
    resposta = cliente.get("/api/nao-existe/")
    assert resposta.status_code == 404
    assert resposta.json()["erro"]["codigo"] == "nao_encontrado"
