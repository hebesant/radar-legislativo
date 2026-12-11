"""Adaptadores da amostra e resolução limitada de dependências reais da fonte."""

from datetime import date

from radar_data.collection_store import Bundle
from radar_data.identity import (
    API_ROOT,
    CollectionError,
    boolean,
    integer,
    list_value,
    object_value,
    source_keys,
    text,
    timestamp,
    uri_id,
)


def numeric(data, field, *, optional=False):
    return integer(data.get(field), field, optional=optional)


def textual(data, field, *, optional=False):
    return text(data.get(field), field, optional=optional)


def optional_object(data, field):
    value = data.get(field)
    return object_value({} if value is None else value, field)


def dated(value, field):
    try:
        return date.fromisoformat(text(value, field))
    except ValueError as error:
        raise CollectionError("data_invalida", f"Data inválida em {field}.") from error


class SampleData:
    def __init__(self, api, *, known=None, targets=None, max_targets=10000):
        self.api = api
        self.bundle = Bundle()
        self.known = known if known is not None else set()
        self.targets = targets if targets is not None else set()
        self.max_targets = max_targets

    def needs(self, resource, target):
        key = (resource, target)
        if key in self.known or key in self.bundle.resolved:
            return False
        self.count_target(resource, target)
        return True

    def count_target(self, resource, target):
        self.targets.add((resource, target))
        if len(self.targets) > self.max_targets:
            raise CollectionError(
                "limite_dependencias",
                "Limite de alvos atingido; dependências pendentes.",
                status="interrompido",
            )

    async def detail(self, resource, identifier):
        data = await self.api.fetch(f"{resource}/{identifier}")
        actual = (
            str(data.get("id")) if resource == "votacoes" else str(numeric(data, "id"))
        )
        if actual != str(identifier):
            raise CollectionError("id_divergente", f"ID divergente em {resource}.")
        return data

    async def legislature(self, identifier):
        if identifier is None or not self.needs("legislaturas", identifier):
            return
        data = await self.detail("legislaturas", identifier)
        self.bundle.add(
            "legislatura",
            {
                "id": identifier,
                "data_inicio": dated(data.get("dataInicio"), "dataInicio"),
                "data_fim": dated(data.get("dataFim"), "dataFim"),
            },
        )
        self.bundle.resolved.add(("legislaturas", identifier))

    async def party(self, uri):
        identifier = uri_id(uri, "partidos")
        if identifier is not None and self.needs("partidos", identifier):
            data = await self.detail("partidos", identifier)
            self.bundle.add(
                "partido",
                {
                    "id": identifier,
                    "sigla": textual(data, "sigla"),
                    "nome": textual(data, "nome"),
                    "url_logo": textual(data, "urlLogo", optional=True),
                },
            )
            self.bundle.resolved.add(("partidos", identifier))
        return identifier

    async def deputy(self, identifier, *, history=False):
        if identifier is None:
            return
        if self.needs("deputados", identifier):
            data = await self.detail("deputados", identifier)
            status = optional_object(data, "ultimoStatus")
            cabinet = optional_object(status, "gabinete")
            self.bundle.add(
                "parlamentar",
                {
                    "id": identifier,
                    "nome": textual(status, "nome", optional=True),
                    "nome_civil": textual(data, "nomeCivil", optional=True),
                    "url_foto": textual(status, "urlFoto", optional=True),
                    "email": textual(status, "email", optional=True)
                    or textual(cabinet, "email", optional=True),
                },
            )
            legislature = numeric(status, "idLegislatura", optional=True)
            if legislature is not None:
                await self.legislature(legislature)
                self.bundle.add(
                    "parlamentar_legislatura",
                    {"parlamentar_id": identifier, "legislatura_id": legislature},
                )
            self.bundle.resolved.add(("deputados", identifier))
        if history and self.needs("historico", identifier):
            rows = await self.api.fetch(f"deputados/{identifier}/historico", many=True)
            for key, row in source_keys(rows):
                if numeric(row, "id") != identifier:
                    raise CollectionError(
                        "id_divergente", "Histórico contém outro parlamentar."
                    )
                legislature = numeric(row, "idLegislatura")
                await self.legislature(legislature)
                party = await self.party(row.get("uriPartido"))
                instant, original = timestamp(
                    row.get("dataHora"), "dataHora", optional=True
                )
                self.bundle.add(
                    "parlamentar_legislatura",
                    {"parlamentar_id": identifier, "legislatura_id": legislature},
                )
                self.bundle.add(
                    "parlamentar_historico",
                    {
                        "parlamentar_id": identifier,
                        "legislatura_id": legislature,
                        "partido_id": party,
                        "uri_partido": row.get("uriPartido"),
                        "sigla_partido": row.get("siglaPartido"),
                        "sigla_uf": row.get("siglaUf"),
                        "nome": row.get("nome"),
                        "nome_eleitoral": row.get("nomeEleitoral"),
                        "url_foto": row.get("urlFoto"),
                        "email": row.get("email"),
                        "situacao": row.get("situacao"),
                        "condicao_eleitoral": row.get("condicaoEleitoral"),
                        "descricao_status": row.get("descricaoStatus"),
                        "data_hora": instant,
                        "data_hora_original": original,
                        "chave_coleta": key,
                        "ativo": True,
                    },
                )
            self.bundle.snapshot("parlamentar_historico", "parlamentar_id", identifier)
            self.bundle.resolved.add(("historico", identifier))

    async def proposition(self, identifier):
        if not self.needs("proposicoes", identifier):
            return
        data = await self.detail("proposicoes", identifier)
        status = optional_object(data, "statusProposicao")
        instant, original = timestamp(data.get("dataApresentacao"), "dataApresentacao")
        self.bundle.add(
            "proposicao",
            {
                "id": identifier,
                "sigla_tipo": textual(data, "siglaTipo"),
                "cod_tipo": numeric(data, "codTipo", optional=True),
                "numero": numeric(data, "numero"),
                "ano": numeric(data, "ano"),
                "ementa": textual(data, "ementa"),
                "ementa_detalhada": textual(data, "ementaDetalhada", optional=True),
                "descricao_tipo": textual(data, "descricaoTipo", optional=True),
                "keywords": textual(data, "keywords", optional=True),
                "data_apresentacao": instant,
                "data_apresentacao_original": original,
                "url_inteiro_teor": textual(data, "urlInteiroTeor", optional=True),
                "cod_situacao": numeric(status, "codSituacao", optional=True),
                "descricao_situacao": textual(
                    status, "descricaoSituacao", optional=True
                ),
                "uri_prop_principal": textual(data, "uriPropPrincipal", optional=True),
                "uri_prop_anterior": textual(data, "uriPropAnterior", optional=True),
                "uri_prop_posterior": textual(data, "uriPropPosterior", optional=True),
            },
        )
        self.bundle.resolved.add(("proposicoes", identifier))

    async def proposition_bundle(self, identifier):
        await self.proposition(identifier)
        authors = await self.api.fetch(f"proposicoes/{identifier}/autores", many=True)
        for row in authors:
            uri = row.get("uri")
            deputy = (
                uri_id(uri, "deputados")
                if isinstance(uri, str) and uri.startswith(API_ROOT + "deputados/")
                else None
            )
            await self.deputy(deputy, history=True)
            self.bundle.add(
                "proposicao_autor",
                {
                    "proposicao_id": identifier,
                    "parlamentar_id": deputy,
                    "nome": textual(row, "nome"),
                    "tipo": textual(row, "tipo"),
                    "cod_tipo": numeric(row, "codTipo", optional=True),
                    "ordem_assinatura": numeric(row, "ordemAssinatura"),
                    "proponente": boolean(row.get("proponente"), "proponente"),
                    "uri_autor": textual(row, "uri", optional=True),
                },
            )
        self.bundle.snapshot("proposicao_autor", "proposicao_id", identifier)
        themes = await self.api.fetch(f"proposicoes/{identifier}/temas", many=True)
        for row in themes:
            code = numeric(row, "codTema")
            self.bundle.add("tema", {"cod": code, "nome": textual(row, "tema")})
            self.bundle.add(
                "proposicao_tema",
                {
                    "proposicao_id": identifier,
                    "cod_tema": code,
                    "relevancia": numeric(row, "relevancia"),
                },
            )
        self.bundle.snapshot("proposicao_tema", "proposicao_id", identifier)
        steps = await self.api.fetch(f"proposicoes/{identifier}/tramitacoes", many=True)
        for row in steps:
            deputy = uri_id(row.get("uriUltimoRelator"), "deputados")
            await self.deputy(deputy, history=True)
            instant, original = timestamp(row.get("dataHora"), "dataHora")
            self.bundle.add(
                "proposicao_tramitacao",
                {
                    "proposicao_id": identifier,
                    "sequencia": numeric(row, "sequencia"),
                    "data_hora": instant,
                    "data_hora_original": original,
                    "ultimo_relator_id": deputy,
                    "sigla_orgao": textual(row, "siglaOrgao"),
                    "uri_orgao": textual(row, "uriOrgao", optional=True),
                    "regime": textual(row, "regime", optional=True),
                    "cod_tipo_tramitacao": str(numeric(row, "codTipoTramitacao")),
                    "descricao_tramitacao": textual(row, "descricaoTramitacao"),
                    "cod_situacao": numeric(row, "codSituacao", optional=True),
                    "descricao_situacao": textual(
                        row, "descricaoSituacao", optional=True
                    ),
                    "despacho": textual(row, "despacho", optional=True),
                    "ambito": textual(row, "ambito", optional=True),
                    "apreciacao": textual(row, "apreciacao", optional=True),
                    "url": textual(row, "url", optional=True),
                },
            )
        self.bundle.snapshot("proposicao_tramitacao", "proposicao_id", identifier)
        related = await self.api.fetch(
            f"proposicoes/{identifier}/relacionadas", many=True
        )
        for row in related:
            other = numeric(row, "id")
            await self.proposition(other)
            self.bundle.add(
                "proposicao_relacionada",
                {"proposicao_id": identifier, "proposicao_relacionada_id": other},
            )
        self.bundle.snapshot("proposicao_relacionada", "proposicao_id", identifier)
        return self.bundle

    async def voting_bundle(self, identifier):
        data = await self.detail("votacoes", identifier)
        instant, original = timestamp(
            data.get("dataHoraRegistro"), "dataHoraRegistro", optional=True
        )
        self.bundle.add(
            "votacao",
            {
                "id": identifier,
                "data": dated(data.get("data"), "data"),
                "data_hora_registro": instant,
                "data_hora_registro_original": original,
                "sigla_orgao": textual(data, "siglaOrgao"),
                "descricao": textual(data, "descricao", optional=True),
                "aprovacao": boolean(data.get("aprovacao"), "aprovacao", optional=True),
                "efeitos_registrados": list_value(
                    data.get("efeitosRegistrados"), "efeitosRegistrados"
                ),
            },
        )
        for field, table in [
            ("objetosPossiveis", "votacao_objeto"),
            ("proposicoesAfetadas", "votacao_proposicao"),
        ]:
            for row in list_value(data.get(field), field):
                other = numeric(row, "id")
                await self.proposition(other)
                self.bundle.add(
                    table, {"votacao_id": identifier, "proposicao_id": other}
                )
            self.bundle.snapshot(table, "votacao_id", identifier)
        votes = await self.api.fetch(f"votacoes/{identifier}/votos", many=True)
        for key, row in source_keys(votes):
            deputy_data = optional_object(row, "deputado_")
            deputy = numeric(deputy_data, "id", optional=True)
            await self.deputy(deputy)
            legislature = numeric(deputy_data, "idLegislatura", optional=True)
            await self.legislature(legislature)
            if deputy is not None and legislature is not None:
                self.bundle.add(
                    "parlamentar_legislatura",
                    {"parlamentar_id": deputy, "legislatura_id": legislature},
                )
            instant, original = timestamp(
                row.get("dataRegistroVoto"), "dataRegistroVoto"
            )
            self.bundle.add(
                "voto",
                {
                    "votacao_id": identifier,
                    "parlamentar_id": deputy,
                    "tipo_voto": textual(row, "tipoVoto"),
                    "data_registro_voto": instant,
                    "data_registro_voto_original": original,
                    "nome_parlamentar": textual(deputy_data, "nome", optional=True),
                    "uri_parlamentar": textual(deputy_data, "uri", optional=True),
                    "sigla_partido": textual(
                        deputy_data, "siglaPartido", optional=True
                    ),
                    "uri_partido": textual(deputy_data, "uriPartido", optional=True),
                    "sigla_uf": textual(deputy_data, "siglaUf", optional=True),
                    "legislatura_id": legislature,
                    "chave_coleta": f"deputado:{deputy}" if deputy is not None else key,
                    "ativo": True,
                },
            )
        self.bundle.snapshot("voto", "votacao_id", identifier)
        return self.bundle
