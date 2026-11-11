"""Conjunto pequeno de dados legislativos para os testes da API."""

import datetime as dt

from legislativo.models import (
    Legislatura,
    Parlamentar,
    ParlamentarHistorico,
    ParlamentarLegislatura,
    Partido,
    Proposicao,
    ProposicaoAutor,
    ProposicaoRelacionada,
    ProposicaoTema,
    ProposicaoTramitacao,
    Tema,
    Votacao,
    VotacaoObjeto,
    VotacaoProposicao,
    Voto,
)


def criar_base():
    l56 = Legislatura.objects.create(id=56, data_inicio=dt.date(2019, 2, 1), data_fim=dt.date(2023, 1, 31))
    l57 = Legislatura.objects.create(id=57, data_inicio=dt.date(2023, 2, 1), data_fim=dt.date(2027, 1, 31))
    pros = Partido.objects.create(id=1, sigla="PROS", nome="Partido Republicano da Ordem Social")
    mdb = Partido.objects.create(id=2, sigla="MDB", nome="Movimento Democrático Brasileiro")

    ana = Parlamentar.objects.create(id=100, nome="Ana Souza", nome_civil="Ana Maria Souza")
    bruno = Parlamentar.objects.create(id=200, nome="Bruno Lima", nome_civil="Bruno Lima")
    ParlamentarLegislatura.objects.create(parlamentar=ana, legislatura=l56)
    ParlamentarLegislatura.objects.create(parlamentar=ana, legislatura=l57)
    ParlamentarLegislatura.objects.create(parlamentar=bruno, legislatura=l57)

    ParlamentarHistorico.objects.create(
        parlamentar=ana, legislatura=l56, partido=pros, sigla_partido="PROS", sigla_uf="AP",
        data_hora_original="2019-02-01T10:00", chave_coleta="h1", descricao_status="Posse",
    )
    ParlamentarHistorico.objects.create(
        parlamentar=ana, legislatura=l56, partido=mdb, sigla_partido="MDB", sigla_uf="AP",
        data_hora_original="2022-03-01T10:00", chave_coleta="h2",
    )
    # Versão anterior que deixou o conjunto validado: nunca deve aparecer.
    ParlamentarHistorico.objects.create(
        parlamentar=ana, legislatura=l56, sigla_partido="XYZ", sigla_uf="SP",
        data_hora_original="2019-02-01T10:00", chave_coleta="h0", ativo=False,
    )
    ParlamentarHistorico.objects.create(
        parlamentar=bruno, legislatura=l57, sigla_partido="MDB", sigla_uf="RS",
        data_hora_original="2023-02-01T10:00", chave_coleta="h3",
    )

    saude = Tema.objects.create(cod=56, nome="Saúde")
    educacao = Tema.objects.create(cod=46, nome="Educação")

    pl = Proposicao.objects.create(
        id=535373, sigla_tipo="PL", numero=3287, ano=2012, ementa="Dispõe sobre saúde pública.",
        data_apresentacao_original="2012-02-14T15:30", cod_situacao=1140,
        descricao_situacao="Aguardando Parecer",
    )
    pec = Proposicao.objects.create(
        id=2344938, sigla_tipo="PEC", numero=45, ano=2019, ementa="Altera o sistema tributário.",
        keywords="tributos,reforma", data_apresentacao_original="2019-04-03T12:00",
    )
    parecer = Proposicao.objects.create(
        id=2443113, sigla_tipo="PRL", numero=1, ano=0, ementa="Parecer.",
        data_apresentacao_original="2024-01-01T00:00",
    )

    ProposicaoTema.objects.create(proposicao=pl, tema=saude, relevancia=0)
    ProposicaoTema.objects.create(proposicao=pec, tema=educacao, relevancia=1)
    ProposicaoAutor.objects.create(
        proposicao=pl, parlamentar=ana, nome="Ana Souza", tipo="Deputado(a)", cod_tipo=10000,
        ordem_assinatura=1, proponente=True,
    )
    ProposicaoAutor.objects.create(
        proposicao=pec, parlamentar=None, nome="Poder Executivo", tipo="Órgão do Poder Executivo",
        ordem_assinatura=1, proponente=True,
    )
    ProposicaoTramitacao.objects.create(
        proposicao=pl, sequencia=2, data_hora_original="2012-03-01T10:00", sigla_orgao="CSAUDE",
        cod_tipo_tramitacao="100", descricao_tramitacao="Recebimento", ultimo_relator=bruno,
    )
    ProposicaoTramitacao.objects.create(
        proposicao=pl, sequencia=1, data_hora_original="2012-02-14T15:30", sigla_orgao="PLEN",
        cod_tipo_tramitacao="100", descricao_tramitacao="Apresentação",
    )
    ProposicaoRelacionada.objects.create(proposicao=pec, proposicao_relacionada=parecer)

    v1 = Votacao.objects.create(
        id="2344938-60", data=dt.date(2023, 7, 6), sigla_orgao="PLEN", descricao="Aprovada a PEC.",
        aprovacao=True, efeitos_registrados=[],
    )
    v2 = Votacao.objects.create(
        id="535373-10", data=dt.date(2022, 5, 10), sigla_orgao="CSAUDE", aprovacao=None,
    )
    VotacaoObjeto.objects.create(votacao=v1, proposicao=pec)
    VotacaoObjeto.objects.create(votacao=v1, proposicao=parecer)
    VotacaoProposicao.objects.create(votacao=v1, proposicao=pec)
    VotacaoObjeto.objects.create(votacao=v2, proposicao=pl)

    Voto.objects.create(
        votacao=v1, parlamentar=ana, tipo_voto="Sim", data_registro_voto_original="2023-07-06T20:00",
        nome_parlamentar="Ana Souza", sigla_partido="MDB", sigla_uf="AP", legislatura=l57,
        chave_coleta="p:100",
    )
    Voto.objects.create(
        votacao=v1, parlamentar=bruno, tipo_voto="Não", data_registro_voto_original="2023-07-06T20:01",
        nome_parlamentar="Bruno Lima", sigla_partido="MDB", sigla_uf="RS", legislatura=l57,
        chave_coleta="p:200",
    )
    Voto.objects.create(
        votacao=v1, parlamentar=None, tipo_voto="Sim", data_registro_voto_original="2023-07-06T20:02",
        nome_parlamentar="Sem Identificação", chave_coleta="c:abc:1",
    )
    Voto.objects.create(
        votacao=v1, parlamentar=None, tipo_voto="Abstenção", data_registro_voto_original="2023-07-06T20:03",
        nome_parlamentar="Versão antiga", chave_coleta="c:old:1", ativo=False,
    )
    Voto.objects.create(
        votacao=v2, parlamentar=ana, tipo_voto="Sim", data_registro_voto_original="2022-05-10T11:00",
        sigla_partido="MDB", sigla_uf="AP", legislatura=l56, chave_coleta="p:100",
    )
