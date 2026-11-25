import pytest

from .dados import criar_base

pytestmark = pytest.mark.django_db


@pytest.fixture
def api(cliente_autenticado):
    criar_base()
    return cliente_autenticado


def ids(resposta, chave="id"):
    return [item[chave] for item in resposta.json()["results"]]


# ---------------------------------------------------------------------------
# Cadastros
# ---------------------------------------------------------------------------


def test_legislaturas(api):
    resposta = api.get("/api/legislaturas/")
    assert resposta.status_code == 200
    assert ids(resposta) == [57, 56]
    assert api.get("/api/legislaturas/56/").json()["data_inicio"] == "2019-02-01"


def test_partidos_e_temas(api):
    assert ids(api.get("/api/partidos/")) == [2, 1]  # ordenado por sigla
    assert ids(api.get("/api/temas/"), "cod") == [46, 56]
    assert api.get("/api/temas/56/").json()["nome"] == "Saúde"


# ---------------------------------------------------------------------------
# Paginação e erros
# ---------------------------------------------------------------------------


def test_paginacao(api):
    resposta = api.get("/api/legislaturas/?itens=1&pagina=2").json()
    assert resposta["count"] == 2
    assert [item["id"] for item in resposta["results"]] == [56]
    assert resposta["previous"] is not None


def test_pagina_inexistente_retorna_404_padronizado(api):
    resposta = api.get("/api/legislaturas/?pagina=99")
    assert resposta.status_code == 404
    assert resposta.json()["erro"]["codigo"] == "nao_encontrado"


def test_recurso_inexistente(api):
    resposta = api.get("/api/proposicoes/1/")
    assert resposta.status_code == 404
    corpo = resposta.json()["erro"]
    assert corpo["status"] == 404 and corpo["mensagem"]


def test_filtro_invalido_retorna_400(api):
    resposta = api.get("/api/proposicoes/?ano=abc")
    assert resposta.status_code == 400
    erro = resposta.json()["erro"]
    assert erro["codigo"] == "requisicao_invalida"
    assert "ano" in erro["detalhes"]


def test_intervalo_de_datas_invertido(api):
    resposta = api.get("/api/votacoes/?data_inicio=2023-12-31&data_fim=2023-01-01")
    assert resposta.status_code == 400
    assert "data_fim" in resposta.json()["erro"]["detalhes"]


def test_ordenacao_invalida_e_ignorada(api):
    assert api.get("/api/proposicoes/?ordering=campo_inexistente").status_code == 200


# ---------------------------------------------------------------------------
# Parlamentares
# ---------------------------------------------------------------------------


def test_parlamentares_lista_e_filtros(api):
    assert ids(api.get("/api/parlamentares/")) == [100, 200]
    assert ids(api.get("/api/parlamentares/?nome=maria")) == [100]
    assert ids(api.get("/api/parlamentares/?legislatura=56")) == [100]
    assert ids(api.get("/api/parlamentares/?sigla_partido=mdb")) == [100, 200]
    assert ids(api.get("/api/parlamentares/?sigla_partido=MDB&legislatura=57")) == [200]
    assert ids(api.get("/api/parlamentares/?sigla_uf=RS")) == [200]


def test_filtro_por_partido_ignora_historico_inativo(api):
    assert ids(api.get("/api/parlamentares/?sigla_partido=XYZ")) == []


def test_parlamentar_detalhe(api):
    corpo = api.get("/api/parlamentares/100/").json()
    assert corpo["nome_civil"] == "Ana Maria Souza"
    assert corpo["legislaturas"] == [56, 57]


def test_historico_somente_correntes(api):
    resposta = api.get("/api/parlamentares/100/historico/").json()
    assert resposta["count"] == 2
    siglas = [item["sigla_partido"] for item in resposta["results"]]
    assert "XYZ" not in siglas
    primeiro = resposta["results"][0]
    assert primeiro["data_hora"] is None
    assert primeiro["data_hora_original"] == "2019-02-01T10:00"


def test_votos_do_parlamentar(api):
    resposta = api.get("/api/parlamentares/100/votos/").json()
    assert [item["votacao"]["id"] for item in resposta["results"]] == ["2344938-60", "535373-10"]
    filtrado = api.get("/api/parlamentares/100/votos/?tipo_voto=sim").json()
    assert filtrado["count"] == 2


def test_proposicoes_do_parlamentar(api):
    assert ids(api.get("/api/parlamentares/100/proposicoes/")) == [535373]
    assert ids(api.get("/api/parlamentares/200/proposicoes/")) == []


# ---------------------------------------------------------------------------
# Proposições
# ---------------------------------------------------------------------------


def test_proposicoes_filtros(api):
    assert ids(api.get("/api/proposicoes/?sigla_tipo=pl,pec")) == [2344938, 535373]
    assert ids(api.get("/api/proposicoes/?ano=0")) == [2443113]
    assert ids(api.get("/api/proposicoes/?tema=56")) == [535373]
    assert ids(api.get("/api/proposicoes/?autor=100")) == [535373]
    assert ids(api.get("/api/proposicoes/?q=tributos")) == [2344938]
    assert ids(api.get("/api/proposicoes/?ordering=ano")) == [2443113, 535373, 2344938]


def test_proposicao_detalhe(api):
    corpo = api.get("/api/proposicoes/535373/").json()
    assert corpo["temas"] == [{"cod": 56, "nome": "Saúde", "relevancia": 0}]
    assert corpo["autores"][0]["parlamentar"]["id"] == 100
    assert corpo["data_apresentacao"] is None

    executivo = api.get("/api/proposicoes/2344938/").json()["autores"][0]
    assert executivo["parlamentar"] is None
    assert executivo["nome"] == "Poder Executivo"


def test_tramitacoes_ordenadas_por_sequencia(api):
    resposta = api.get("/api/proposicoes/535373/tramitacoes/").json()
    assert [item["sequencia"] for item in resposta["results"]] == [1, 2]
    assert resposta["results"][1]["ultimo_relator"]["id"] == 200


def test_relacionadas_na_direcao_observada(api):
    assert ids(api.get("/api/proposicoes/2344938/relacionadas/")) == [2443113]
    # Sem associação inversa fabricada.
    assert ids(api.get("/api/proposicoes/2443113/relacionadas/")) == []


def test_votacoes_da_proposicao_informam_os_papeis(api):
    pec = api.get("/api/proposicoes/2344938/votacoes/").json()["results"]
    assert pec == [
        {
            "id": "2344938-60",
            "data": "2023-07-06",
            "sigla_orgao": "PLEN",
            "descricao": "Aprovada a PEC.",
            "aprovacao": True,
            "objeto_possivel": True,
            "afetada": True,
        }
    ]
    parecer = api.get("/api/proposicoes/2443113/votacoes/").json()["results"][0]
    assert parecer["objeto_possivel"] is True and parecer["afetada"] is False


# ---------------------------------------------------------------------------
# Votações
# ---------------------------------------------------------------------------


def test_votacoes_filtros(api):
    assert ids(api.get("/api/votacoes/")) == ["2344938-60", "535373-10"]
    assert ids(api.get("/api/votacoes/?data_inicio=2023-01-01")) == ["2344938-60"]
    assert ids(api.get("/api/votacoes/?sigla_orgao=csaude")) == ["535373-10"]
    assert ids(api.get("/api/votacoes/?aprovacao=true")) == ["2344938-60"]
    # aprovação nula não é tratada como rejeição
    assert ids(api.get("/api/votacoes/?aprovacao=false")) == []
    assert ids(api.get("/api/votacoes/?proposicao=2443113")) == ["2344938-60"]


def test_votacao_detalhe(api):
    corpo = api.get("/api/votacoes/2344938-60/").json()
    assert [p["id"] for p in corpo["objetos_possiveis"]] == [2344938, 2443113]
    assert [p["id"] for p in corpo["proposicoes_afetadas"]] == [2344938]
    assert corpo["efeitos_registrados"] == []
    # Placar conta apenas votos correntes (a abstenção inativa fica de fora).
    assert corpo["placar"] == [{"tipo_voto": "Sim", "total": 2}, {"tipo_voto": "Não", "total": 1}]

    sem_aprovacao = api.get("/api/votacoes/535373-10/").json()
    assert sem_aprovacao["aprovacao"] is None
    assert sem_aprovacao["efeitos_registrados"] is None


def test_votos_da_votacao(api):
    resposta = api.get("/api/votacoes/2344938-60/votos/").json()
    assert resposta["count"] == 3
    nomes = [voto["nome_parlamentar"] for voto in resposta["results"]]
    assert "Versão antiga" not in nomes
    sem_id = next(v for v in resposta["results"] if v["nome_parlamentar"] == "Sem Identificação")
    assert sem_id["parlamentar"] is None

    assert api.get("/api/votacoes/2344938-60/votos/?sigla_uf=rs").json()["count"] == 1
    assert api.get("/api/votacoes/2344938-60/votos/?tipo_voto=Sim").json()["count"] == 2


def test_sub_rota_com_pai_inexistente(api):
    resposta = api.get("/api/votacoes/nao-existe/votos/?tipo_voto=Sim")
    assert resposta.status_code == 404
    assert resposta.json()["erro"]["codigo"] == "nao_encontrado"


# ---------------------------------------------------------------------------
# Datas sem fuso, tipos e estatísticas
# ---------------------------------------------------------------------------


def test_ordenacao_por_data_apresentacao_usa_texto_original(api):
    # Na base real o instante UTC é nulo (a Câmara não informa o fuso);
    # a ordenação cronológica precisa funcionar mesmo assim.
    assert ids(api.get("/api/proposicoes/?ordering=-data_apresentacao")) == [2443113, 2344938, 535373]
    assert ids(api.get("/api/proposicoes/?ordering=data_apresentacao")) == [535373, 2344938, 2443113]


def test_ordenacao_por_data_nas_proposicoes_do_parlamentar(api):
    assert api.get("/api/parlamentares/100/proposicoes/?ordering=-data_apresentacao").status_code == 200


def test_tramitacoes_ordenadas_por_data(api):
    resposta = api.get("/api/proposicoes/535373/tramitacoes/?ordering=-data_hora")
    assert [t["sequencia"] for t in resposta.json()["results"]] == [2, 1]


def test_tipos_de_proposicao(api):
    resposta = api.get("/api/proposicoes/tipos/")
    assert resposta.status_code == 200
    assert {t["sigla_tipo"]: t["total"] for t in resposta.json()} == {"PL": 1, "PEC": 1, "PRL": 1}


def test_estatisticas(api):
    resposta = api.get("/api/estatisticas/")
    assert resposta.status_code == 200
    dados = resposta.json()
    assert dados["proposicoes"] == 3
    assert dados["parlamentares"] == 2
    assert dados["votacoes"] == 2
    assert dados["votos"] == 4  # o voto inativo não conta
    assert dados["partidos"] == 2
    assert dados["por_legislatura"] == [
        {"legislatura": 57, "parlamentares": 2},
        {"legislatura": 56, "parlamentares": 1},
    ]


def test_estatisticas_exige_login_sem_leitura_publica(cliente):
    assert cliente.get("/api/estatisticas/").status_code == 401


def test_tramitacoes_no_mesmo_horario_desempatam_pela_sequencia(api):
    from legislativo.models import Proposicao, ProposicaoTramitacao

    pl = Proposicao.objects.get(id=535373)
    # Mesmo horário, sequências fora da ordem de inserção (caso real das seq. 110/111).
    for seq in (11, 10):
        ProposicaoTramitacao.objects.create(
            proposicao=pl, sequencia=seq, data_hora_original="2013-01-01T10:00", sigla_orgao="PLEN",
            cod_tipo_tramitacao="100", descricao_tramitacao="Despacho",
        )
    resposta = api.get("/api/proposicoes/535373/tramitacoes/?ordering=data_hora")
    assert [t["sequencia"] for t in resposta.json()["results"]] == [1, 2, 10, 11]
