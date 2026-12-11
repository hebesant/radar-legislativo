"""Descoberta e carga histórica da Câmara por intervalos auditáveis."""

import re
from calendar import monthrange
from dataclasses import dataclass, replace
from datetime import date, timedelta

import sqlalchemy as sa

from radar_data import schema as s
from radar_data.identity import CollectionError
from radar_data.sample_data import dated, numeric, textual

PROFILE = "historico-v1"
DISCOVERY = {
    "descobrir_apresentacao": ("proposicoes", "dataApresentacaoInicio", "dataApresentacaoFim"),
    "descobrir_atividade": ("proposicoes", "dataInicio", "dataFim"),
    "descobrir_votacoes": ("votacoes", "dataInicio", "dataFim"),
}


def month_windows(start, end):
    while start <= end:
        last = min(end, start.replace(day=monthrange(start.year, start.month)[1]))
        yield start, last
        start = last + timedelta(days=1)


@dataclass(frozen=True)
class HistoricalScope:
    legislatures: tuple[int, ...] = (55, 56, 57)
    types: tuple[str, ...] = ("PL", "PLP", "PEC", "MPV")
    start: date | None = None
    end: date | None = None

    def __post_init__(self):
        if not self.legislatures or any(value <= 0 for value in self.legislatures):
            raise ValueError("Informe legislaturas com identificadores positivos.")
        if not self.types or any(
            not re.fullmatch(r"[A-Z][A-Z0-9]*", value) for value in self.types
        ):
            raise ValueError("Informe siglas de tipos como PL, PLP, PEC e MPV.")
        if self.start is not None and self.end is not None and self.start > self.end:
            raise ValueError("A data inicial deve ser anterior ou igual à data final.")

    def with_cutoff(self, today):
        if self.end is not None and self.end > today:
            raise ValueError("A data final não pode estar no futuro.")
        return replace(self, end=self.end or today)

    def parameters(self):
        return {
            "legislaturas": list(dict.fromkeys(self.legislatures)),
            "tipos": list(dict.fromkeys(self.types)),
            "inicio": self.start.isoformat() if self.start is not None else None,
            "fim": self.end.isoformat(),
        }

    @classmethod
    def from_parameters(cls, values):
        return cls(
            tuple(values["legislaturas"]),
            tuple(values["tipos"]),
            date.fromisoformat(values["inicio"]) if values["inicio"] else None,
            date.fromisoformat(values["fim"]),
        )

    def initial_tasks(self):
        return [("descobrir_legislatura", value, {}) for value in self.legislatures]

    async def process(self, store, builder, resource, target, params):
        if resource == "descobrir_legislatura":
            await self.discover_legislature(builder, int(target))
        elif resource == "descobrir_deputados":
            rows = await builder.api.fetch(
                "deputados", many=True, filters={"idLegislatura": target},
            )
            for identifier in dict.fromkeys(numeric(row, "id") for row in rows):
                builder.count_target("deputados", identifier)
                builder.bundle.tasks.append(
                    ("historico_parlamentar", identifier, {"legislatura": int(target)})
                )
        elif resource in DISCOVERY:
            await self.discover_window(builder, resource, params)
        elif resource == "historico_parlamentar":
            identifier = int(target)
            legislature = params["legislatura"]
            await builder.legislature(legislature)
            await builder.deputy(identifier, history=True)
            builder.bundle.add(
                "parlamentar_legislatura",
                {"parlamentar_id": identifier, "legislatura_id": legislature},
            )
        elif resource == "historico_proposicao":
            await builder.proposition_bundle(int(target))
        elif resource == "historico_votacao":
            await builder.voting_bundle(target)
            self.queue_voting_propositions(store, builder)
        else:
            raise CollectionError("recurso_invalido", "Recurso desconhecido na coleta histórica.")

    async def discover_legislature(self, builder, target):
        await builder.legislature(target)
        legislature = builder.bundle.rows["legislatura"][(target,)]
        start = legislature["data_inicio"]
        end = min(legislature["data_fim"], self.end)
        if self.start is not None:
            start = max(start, self.start)
        builder.bundle.tasks.append(("descobrir_deputados", target, {}))
        for first, last in month_windows(start, end):
            for resource in DISCOVERY:
                filters = {"inicio": first.isoformat(), "fim": last.isoformat()}
                if resource != "descobrir_votacoes":
                    filters["tipos"] = list(dict.fromkeys(self.types))
                builder.bundle.tasks.append((resource, target, filters))

    async def discover_window(self, builder, resource, params):
        path, start_filter, end_filter = DISCOVERY[resource]
        filters = {start_filter: params["inicio"], end_filter: params["fim"]}
        if "tipos" in params:
            filters["siglaTipo"] = ",".join(params["tipos"])
        rows = await builder.api.fetch(path, many=True, filters=filters)
        seen = set()
        for row in rows:
            if path == "votacoes":
                identifier = textual(row, "id")
                day = dated(row.get("data"), "data").isoformat()
                if not re.fullmatch(r"[A-Za-z0-9-]+", identifier):
                    raise CollectionError("id_invalido", "Identificador de votação inválido.")
                if not params["inicio"] <= day <= params["fim"]:
                    raise CollectionError("votacao_fora_escopo", "Votação fora do intervalo.")
                task = "historico_votacao"
            else:
                identifier = numeric(row, "id")
                if textual(row, "siglaTipo") not in params["tipos"]:
                    raise CollectionError("tipo_fora_escopo", "Proposição com tipo fora do filtro.")
                task = "historico_proposicao"
            if identifier in seen:
                raise CollectionError("id_repetido", "Listagem paginada repetiu um identificador.")
            seen.add(identifier)
            builder.count_target(path, identifier)
            builder.bundle.tasks.append((task, identifier, {}))

    def queue_voting_propositions(self, store, builder):
        bundle = builder.bundle
        linked = {
            row["proposicao_id"]
            for name in ("votacao_objeto", "votacao_proposicao")
            for row in bundle.rows[name].values()
        }
        types = {row["id"]: row["sigla_tipo"] for row in bundle.rows["proposicao"].values()}
        missing = linked.difference(types)
        if missing:
            with store.connection.begin():
                rows = store.connection.execute(
                    sa.select(s.proposicao.c.id, s.proposicao.c.sigla_tipo)
                    .where(s.proposicao.c.id.in_(missing))
                )
                types.update(rows.all())
        bundle.tasks.extend(
            ("historico_proposicao", identifier, {})
            for identifier in sorted(linked)
            if types[identifier] in self.types
        )
