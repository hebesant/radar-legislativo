"""Confere os models não gerenciados com o modelo JSON aprovado do data-api.

Se o esquema mudar no data-api (Alembic + JSON) e os models não acompanharem,
este teste falha. O JSON fica em docs/dados-coleta, fora de backend/; dentro
do contêiner do backend (que monta apenas ./backend) o teste é pulado.
"""

import json
from pathlib import Path

import pytest
from django.apps import apps

PASTA_DOCS = Path(__file__).resolve().parents[2] / "docs" / "dados-coleta"
ARQUIVOS = sorted(PASTA_DOCS.glob("Radar_Legislativo_*.json")) if PASTA_DOCS.exists() else []

pytestmark = pytest.mark.skipif(not ARQUIVOS, reason="Modelo JSON de docs/dados-coleta indisponível.")


@pytest.fixture(scope="module")
def tabelas_json():
    with ARQUIVOS[0].open(encoding="utf-8") as arquivo:
        modelo = json.load(arquivo)
    return {tabela["name"]: tabela for tabela in modelo["tables"]}


def modelos_legislativos():
    return list(apps.get_app_config("legislativo").get_models())


def test_toda_tabela_mapeada_existe_no_modelo(tabelas_json):
    for modelo in modelos_legislativos():
        assert modelo._meta.db_table in tabelas_json, modelo._meta.db_table


def test_tabelas_operacionais_de_coleta_nao_sao_expostas():
    tabelas = {modelo._meta.db_table for modelo in modelos_legislativos()}
    assert not {t for t in tabelas if t.startswith("coleta_")}


def test_tabelas_de_dominio_estao_todas_mapeadas(tabelas_json):
    dominio = {nome for nome in tabelas_json if not nome.startswith("coleta_")}
    mapeadas = {modelo._meta.db_table for modelo in modelos_legislativos()}
    assert dominio == mapeadas


@pytest.mark.parametrize("modelo", modelos_legislativos(), ids=lambda m: m._meta.db_table)
def test_colunas_e_nulidade_conferem(modelo, tabelas_json):
    tabela = tabelas_json[modelo._meta.db_table]
    esperado = {campo["name"]: campo for campo in tabela["fields"]}
    colunas = {campo.column: campo for campo in modelo._meta.concrete_fields}

    assert set(colunas) == set(esperado)
    for nome, campo in colunas.items():
        if campo.primary_key:
            assert esperado[nome]["primary"], nome
            continue
        assert campo.null is (not esperado[nome]["notNull"]), f"{modelo._meta.db_table}.{nome}"


def test_models_nao_sao_gerenciados_pelo_django():
    # O conftest liga `managed` apenas durante a sessão de testes; a declaração
    # original fica no Meta abstrato compartilhado.
    from legislativo.models import ModeloLegislativo

    assert ModeloLegislativo._meta.managed is False
