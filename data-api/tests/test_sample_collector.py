"""Amostra completa com HTTP controlado e PostgreSQL exclusivo de testes."""

import asyncio
import os
import unittest
from copy import deepcopy
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from unittest.mock import patch

import httpx
import sqlalchemy as sa
from alembic import command
from alembic.config import Config
from radar_data import schema as s
from radar_data.camara import CamaraClient, retry_at
from radar_data.collection_store import SAMPLE_LOCK, CollectionStore
from radar_data.database import create_database_engine, database_url
from radar_data.historical import HistoricalScope, month_windows
from radar_data.identity import (
    API_ROOT,
    CollectionError,
    boolean,
    source_keys,
    task_key,
    timestamp,
)
from radar_data.sample import SampleConfig, run_collection, run_sample

TEST_URL = os.environ.get("RADAR_TEST_DATABASE_URL")
PROJECT = Path(__file__).resolve().parents[1]


class FixtureAPI:
    def __init__(self):
        self.calls = []
        self.overrides = {}
        self.rows = {
            "legislaturas/57": {
                "id": 57,
                "dataInicio": "2023-02-01",
                "dataFim": "2027-01-31",
            },
            "partidos/1": {
                "id": 1,
                "sigla": "TST",
                "nome": "Partido de teste",
                "urlLogo": None,
            },
            "proposicoes/10": self.proposition(10, 2020),
            "proposicoes/11": self.proposition(11, 0),
            "proposicoes/10/autores": [
                {
                    "uri": API_ROOT + "deputados/70",
                    "nome": "Nome histórico",
                    "codTipo": 10000,
                    "tipo": "Deputado(a)",
                    "ordemAssinatura": 1,
                    "proponente": 1,
                },
                {
                    "uri": API_ROOT + "orgaos/253",
                    "nome": "Poder Executivo",
                    "codTipo": 30000,
                    "tipo": "Órgão do Poder Executivo",
                    "ordemAssinatura": 2,
                    "proponente": 0,
                },
            ],
            "proposicoes/10/temas": [
                {"codTema": 34, "tema": "Administração Pública", "relevancia": 0}
            ],
            "proposicoes/10/tramitacoes": [
                self.step(1, "Primeiro despacho"),
                self.step(2, "Outro despacho"),
            ],
            "proposicoes/10/relacionadas": [{"id": 11}],
            "votacoes/20-1": {
                "id": "20-1",
                "data": "2024-06-25",
                "dataHoraRegistro": None,
                "siglaOrgao": "PLEN",
                "descricao": "Mantido o texto",
                "aprovacao": None,
                "efeitosRegistrados": [],
                "objetosPossiveis": [{"id": 11}],
                "proposicoesAfetadas": [{"id": 10}],
            },
            "votacoes/20-1/votos": [self.vote(70), self.vote(71), self.vote(None)],
        }
        for identifier in [70, 71]:
            self.rows[f"deputados/{identifier}"] = {
                "id": identifier,
                "nomeCivil": f"Pessoa {identifier}",
                "ultimoStatus": {
                    "nome": f"Nome atual {identifier}",
                    "idLegislatura": 57,
                    "urlFoto": None,
                    "email": None,
                    "gabinete": {"email": None},
                },
            }
        event = {
            "id": 70,
            "idLegislatura": 57,
            "uriPartido": API_ROOT + "partidos/1",
            "siglaPartido": "ANTIGA",
            "siglaUf": "SP",
            "nome": "Nome histórico",
            "dataHora": "2023-02-01T00:00",
            "situacao": None,
        }
        self.rows["deputados/70/historico"] = [event, deepcopy(event)]

    @staticmethod
    def proposition(identifier, year):
        return {
            "id": identifier,
            "siglaTipo": "PL" if year else "PRL",
            "codTipo": 139,
            "numero": 1,
            "ano": year,
            "ementa": "Texto da proposição",
            "dataApresentacao": "2024-06-25T13:43",
            "statusProposicao": {"codSituacao": None, "descricaoSituacao": None},
        }

    @staticmethod
    def step(sequence, description):
        return {
            "sequencia": sequence,
            "dataHora": "2024-06-25T13:43",
            "siglaOrgao": "PLEN",
            "uriOrgao": API_ROOT + "orgaos/180",
            "uriUltimoRelator": API_ROOT + "deputados/70",
            "codTipoTramitacao": "100",
            "descricaoTramitacao": "Apresentação",
            "despacho": description,
            "codSituacao": None,
            "descricaoSituacao": None,
        }

    @staticmethod
    def vote(identifier):
        return {
            "tipoVoto": "Sim",
            "dataRegistroVoto": "2024-06-25T13:43:12",
            "deputado_": {
                "id": identifier,
                "nome": "Nome no voto",
                "siglaPartido": "ANTIGA",
                "uriPartido": None,
                "siglaUf": "SP",
                "idLegislatura": 57,
                "uri": API_ROOT + f"deputados/{identifier}" if identifier else None,
            },
        }

    async def __call__(self, request):
        path = request.url.path.removeprefix("/api/v2/")
        self.calls.append(str(request.url))
        if path in self.overrides:
            value = self.overrides[path]
            if callable(value):
                return value(request)
            return value
        if path not in self.rows:
            return httpx.Response(404, json={"erro": "não encontrado"})
        return httpx.Response(
            200,
            json={
                "dados": self.rows[path],
                "links": [{"rel": "self", "href": str(request.url)}],
            },
        )


class SourceIdentityTests(unittest.TestCase):
    def test_month_windows_respect_civil_dates_and_leap_year(self):
        self.assertEqual(
            list(month_windows(date(2019, 12, 30), date(2020, 3, 2))),
            [
                (date(2019, 12, 30), date(2019, 12, 31)),
                (date(2020, 1, 1), date(2020, 1, 31)),
                (date(2020, 2, 1), date(2020, 2, 29)),
                (date(2020, 3, 1), date(2020, 3, 2)),
            ],
        )

    def test_retry_after_accepts_seconds_dates_and_rejects_overflow(self):
        received = datetime(2024, 6, 25, tzinfo=UTC)
        self.assertEqual(retry_at("120", received), received + timedelta(seconds=120))
        self.assertEqual(
            retry_at("Tue, 25 Jun 2024 00:02:00 GMT", received),
            received + timedelta(seconds=120),
        )
        self.assertIsNone(retry_at("999999999999999999999999", received))
        self.assertIsNone(retry_at("inválido", received))

    def test_task_identity_is_stable_and_includes_filters(self):
        self.assertEqual(
            task_key("voto", "20-1", {"a": 1, "b": 2}),
            task_key("voto", "20-1", {"b": 2, "a": 1}),
        )
        self.assertNotEqual(
            task_key("voto", "20-1", {"a": 1}), task_key("voto", "20-1", {"a": 2})
        )

    def test_duplicate_occurrences_are_preserved(self):
        first = [key for key, _ in source_keys([{"a": 1}, {"b": 2}, {"a": 1}])]
        reordered = [key for key, _ in source_keys([{"a": 1}, {"a": 1}, {"b": 2}])]
        self.assertEqual(set(first), set(reordered))
        self.assertEqual(len(set(first)), 3)

    def test_timestamps_require_explicit_offset_and_booleans_are_strict(self):
        self.assertIsNone(timestamp("2024-06-25T13:43", "data")[0])
        self.assertEqual(timestamp("2024-06-25T13:43-03:00", "data")[0].hour, 16)
        self.assertEqual(
            timestamp("2024-06-25T13:43Z", "data")[0].utcoffset(), timedelta(0)
        )
        self.assertTrue(boolean("1", "proponente"))
        self.assertFalse(boolean("0", "proponente"))
        for value in [None, "false", 1.0]:
            with self.subTest(value=value), self.assertRaises(CollectionError):
                boolean(value, "proponente")


@unittest.skipUnless(
    TEST_URL, "Defina RADAR_TEST_DATABASE_URL para PostgreSQL descartável."
)
class SamplePostgreSQLTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not (database_url(TEST_URL).database or "").startswith("radar_schema_test"):
            raise ValueError("Os testes exigem banco exclusivo radar_schema_test*.")
        cls.engine = create_database_engine(TEST_URL)
        config = Config(str(PROJECT / "alembic.ini"))
        with cls.engine.connect() as connection:
            config.attributes["connection"] = connection
            command.upgrade(config, "head")

    @classmethod
    def tearDownClass(cls):
        cls.engine.dispose()

    def setUp(self):
        with self.engine.begin() as connection:
            names = ", ".join(s.metadata.tables)
            connection.execute(sa.text(f"TRUNCATE {names} RESTART IDENTITY CASCADE"))
        self.source = FixtureAPI()
        self.config = SampleConfig(
            propositions=(10,), votings=("20-1",), legislatures=(57,), interval=0
        )

    def run_sample(self, config=None, origin=None):
        return asyncio.run(
            run_sample(
                self.engine,
                config or self.config,
                transport=httpx.MockTransport(self.source),
                origin=origin,
            )
        )

    def rows(self, table):
        with self.engine.connect() as connection:
            return list(connection.execute(sa.select(table)).mappings())

    def test_historical_discovery_resumes_whole_window_and_publishes_dependencies(self):
        self.source.rows["deputados"] = [{"id": 70}, {"id": 70}]
        self.source.rows["votacoes"] = [{"id": "20-1", "data": "2024-06-25"}]
        self.source.rows["votacoes/20-1"]["proposicoesAfetadas"].append({"id": 13})
        for target in (12, 13):
            self.source.rows[f"proposicoes/{target}"] = self.source.proposition(target, 2024)
            for endpoint in ("autores", "temas", "tramitacoes", "relacionadas"):
                self.source.rows[f"proposicoes/{target}/{endpoint}"] = []

        def proposals(request):
            page = int(request.url.params["pagina"])
            links = [{"rel": "self", "href": str(request.url)}]
            if "dataApresentacaoInicio" in request.url.params:
                data = [{"id": 10 if page == 1 else 12, "siglaTipo": "PL"}]
                second = str(request.url.copy_set_param("pagina", 2))
                links.append({"rel": "last", "href": second})
                if page == 1:
                    links.append({"rel": "next", "href": second})
            else:
                data = [{"id": 10, "siglaTipo": "PL"}]
            return httpx.Response(200, json={"dados": data, "links": links})

        self.source.overrides["proposicoes"] = proposals
        scope = HistoricalScope((57,), ("PL",), date(2024, 6, 1), date(2024, 6, 30))

        def historical(config, requested_scope, origin=None):
            return asyncio.run(run_collection(
                self.engine, config, historical=requested_scope,
                transport=httpx.MockTransport(self.source), origin=origin,
            ))

        first = historical(SampleConfig(interval=0, max_requests=6), scope)
        self.assertEqual(first["status"], "interrompida")
        self.assertFalse(any(row["recurso"] == "historico_proposicao" for row in self.rows(s.coleta_item)))
        result = historical(SampleConfig(interval=0), HistoricalScope(), first["execucao_id"])
        self.assertEqual(result["status"], "sucesso")
        executions = sorted(self.rows(s.coleta_execucao), key=lambda row: row["id"])
        self.assertFalse(executions[0]["descoberta_concluida"])
        self.assertTrue(executions[1]["descoberta_concluida"])
        self.assertEqual(executions[1]["parametros"]["escopo"], scope.parameters())
        self.assertEqual(sorted(row["id"] for row in self.rows(s.proposicao)), [10, 11, 12, 13])
        self.assertEqual(len(self.rows(s.voto)), 3)
        self.assertEqual(len(self.rows(s.parlamentar_legislatura)), 2)
        detail = [row["chave_recurso"] for row in self.rows(s.coleta_item)
                  if row["recurso"] == "historico_proposicao"]
        self.assertCountEqual(detail, ["10", "12", "13"])
        self.assertEqual(sum("legislaturas/57" in url for url in self.source.calls), 2)
        pages = [httpx.URL(url).params["pagina"] for url in self.source.calls
                 if "dataApresentacaoInicio" in url]
        self.assertEqual(pages, ["1", "1", "2"])
        with self.assertRaisesRegex(CollectionError, "já foi retomada"):
            historical(SampleConfig(interval=0), scope, first["execucao_id"])

    def test_complete_sample_and_second_run_are_idempotent(self):
        result = self.run_sample()
        self.assertEqual(result["status"], "sucesso")
        counts = {
            name: len(self.rows(getattr(s, name)))
            for name in [
                "parlamentar",
                "parlamentar_historico",
                "proposicao",
                "proposicao_autor",
                "proposicao_tramitacao",
                "voto",
            ]
        }
        self.assertEqual(counts["parlamentar_historico"], 2)
        self.assertEqual(counts["voto"], 3)
        authors = self.rows(s.proposicao_autor)
        self.assertIsNone(
            next(row for row in authors if row["nome"] == "Poder Executivo")[
                "parlamentar_id"
            ]
        )
        self.assertEqual(self.rows(s.parlamentar)[0]["nome"], "Nome atual 70")
        self.assertEqual(self.rows(s.voto)[0]["nome_parlamentar"], "Nome no voto")
        self.assertTrue(
            all(row["data_registro_voto"] is None for row in self.rows(s.voto))
        )
        self.assertEqual(self.run_sample()["status"], "sucesso")
        self.assertEqual(
            counts, {name: len(self.rows(getattr(s, name))) for name in counts}
        )
        last = max(row["id"] for row in self.rows(s.coleta_execucao))
        items = [row for row in self.rows(s.coleta_item) if row["execucao_id"] == last]
        self.assertTrue(
            all(
                row["registros_inseridos"]
                == row["registros_atualizados"]
                == row["registros_desativados"]
                == 0
                for row in items
            )
        )
        self.assertTrue(
            all(row["utilizada_na_gravacao"] for row in self.rows(s.coleta_requisicao))
        )

    def test_conflicting_steps_rollback_bundle_but_keep_responses(self):
        config = SampleConfig(
            propositions=(10,), votings=(), legislatures=(57,), interval=0
        )
        self.assertEqual(self.run_sample(config)["status"], "sucesso")
        before = self.rows(s.proposicao)
        self.source.rows["proposicoes/10"]["ementa"] = "Não publicar"
        self.source.rows["proposicoes/10/tramitacoes"] = [
            self.source.step(1, "A"),
            self.source.step(1, "B"),
        ]
        result = self.run_sample(config)
        self.assertEqual(result["status"], "parcial")
        self.assertEqual(self.rows(s.proposicao), before)
        item = next(
            row
            for row in self.rows(s.coleta_item)
            if row["execucao_id"] == result["execucao_id"]
            and row["recurso"] == "amostra_proposicao"
        )
        self.assertEqual(item["status"], "inconsistente")
        requests = [
            row
            for row in self.rows(s.coleta_requisicao)
            if row["item_id"] == item["id"]
        ]
        self.assertTrue(
            requests
            and all(
                row["corpo_resposta"] and not row["utilizada_na_gravacao"]
                for row in requests
            )
        )

    def test_changed_votes_update_deactivate_and_reactivate(self):
        self.run_sample()
        original = deepcopy(self.source.rows["votacoes/20-1/votos"])
        self.source.rows["votacoes/20-1/votos"] = [original[0], original[2]]
        self.source.rows["votacoes/20-1/votos"][0]["tipoVoto"] = "Não"
        self.assertEqual(self.run_sample()["status"], "sucesso")
        votes = self.rows(s.voto)
        self.assertEqual(len(votes), 3)
        self.assertFalse(
            next(row for row in votes if row["parlamentar_id"] == 71)["ativo"]
        )
        self.assertEqual(
            next(row for row in votes if row["parlamentar_id"] == 70)["tipo_voto"],
            "Não",
        )
        self.source.rows["votacoes/20-1/votos"] = original
        self.assertEqual(self.run_sample()["status"], "sucesso")
        self.assertTrue(all(row["ativo"] for row in self.rows(s.voto)))

    def test_missing_vote_page_preserves_previous_data(self):
        self.run_sample()
        before = self.rows(s.voto)
        self.source.overrides["votacoes/20-1/votos"] = httpx.Response(
            200, text="<html>erro temporário</html>"
        )
        self.assertEqual(self.run_sample()["status"], "parcial")
        self.assertEqual(self.rows(s.voto), before)
        self.assertTrue(
            any(
                row["corpo_resposta"] == "<html>erro temporário</html>"
                and not row["utilizada_na_gravacao"]
                for row in self.rows(s.coleta_requisicao)
            )
        )
        self.assertTrue(
            any(
                row["codigo"] == "json_invalido"
                for row in self.rows(s.coleta_ocorrencia)
            )
        )

    def test_empty_snapshot_does_not_silently_deactivate_old_votes(self):
        self.run_sample()
        self.source.rows["votacoes/20-1/votos"] = []
        self.assertEqual(self.run_sample()["status"], "parcial")
        self.assertTrue(all(row["ativo"] for row in self.rows(s.voto)))

    def test_duplicate_json_properties_are_not_silently_discarded(self):
        self.source.overrides["legislaturas/57"] = httpx.Response(
            200, text='{"dados":{},"dados":[],"links":[]}'
        )
        result = self.run_sample(
            SampleConfig(propositions=(), votings=(), legislatures=(57,), interval=0)
        )
        self.assertEqual(result["status"], "falha")
        self.assertEqual(self.rows(s.legislatura), [])
        self.assertEqual(self.rows(s.coleta_ocorrencia)[0]["codigo"], "json_invalido")

    def test_retry_after_larger_than_budget_interrupts_without_early_retry(self):
        self.source.overrides["legislaturas/57"] = httpx.Response(
            429, headers={"retry-after": "3600"}, text="aguarde"
        )
        config = SampleConfig(
            propositions=(), votings=(), legislatures=(57,), interval=0, max_seconds=60
        )
        self.assertEqual(self.run_sample(config)["status"], "interrompida")
        self.assertEqual(len(self.source.calls), 1)
        self.assertFalse(self.rows(s.coleta_requisicao)[0]["utilizada_na_gravacao"])

    def test_pagination_follows_next_and_rejects_changed_scope(self):
        path = "proposicoes/10/relacionadas"
        self.source.rows["proposicoes/12"] = self.source.proposition(12, 0)

        def pages(request):
            page = request.url.params.get("pagina")
            return httpx.Response(
                200,
                json={
                    "dados": [{"id": 12 if page == "2" else 11}],
                    "links": []
                    if page == "2"
                    else [{"rel": "next", "href": API_ROOT + path + "?pagina=2"}],
                },
            )

        self.source.overrides[path] = pages
        self.assertEqual(self.run_sample()["status"], "sucesso")
        self.assertEqual(len(self.rows(s.proposicao_relacionada)), 2)
        self.source.overrides[path] = httpx.Response(
            200,
            json={
                "dados": [{"id": 11}],
                "links": [
                    {
                        "rel": "next",
                        "href": "https://outro.exemplo/api/v2/proposicoes/10/relacionadas",
                    }
                ],
            },
        )
        self.assertEqual(self.run_sample()["status"], "parcial")
        self.assertEqual(len(self.rows(s.proposicao_relacionada)), 2)

    def test_retry_keeps_failed_attempt_and_uses_only_selected_response(self):
        attempts = []

        def unstable(request):
            attempts.append(1)
            if len(attempts) == 1:
                return httpx.Response(
                    503, headers={"retry-after": "0"}, text="indisponível"
                )
            return httpx.Response(
                200, json={"dados": self.source.rows["legislaturas/57"], "links": []}
            )

        self.source.overrides["legislaturas/57"] = unstable
        original_wait = CamaraClient.wait

        async def immediate(client, seconds):
            await original_wait(client, 0)

        with patch.object(CamaraClient, "wait", immediate):
            self.assertEqual(self.run_sample()["status"], "sucesso")
        requests = self.rows(s.coleta_requisicao)
        self.assertEqual(requests[0]["status_http"], 503)
        self.assertFalse(requests[0]["utilizada_na_gravacao"])
        self.assertTrue(requests[1]["utilizada_na_gravacao"])

    def test_request_budget_can_be_resumed_without_reopening_old_items(self):
        initial = self.run_sample(
            SampleConfig(
                propositions=(10,),
                votings=("20-1",),
                legislatures=(57,),
                interval=0,
                max_requests=1,
            )
        )
        self.assertEqual(initial["status"], "interrompida")
        old_items = self.rows(s.coleta_item)
        resumed = self.run_sample(origin=initial["execucao_id"])
        self.assertEqual(resumed["status"], "sucesso")
        self.assertEqual(
            [
                r
                for r in self.rows(s.coleta_item)
                if r["execucao_id"] == initial["execucao_id"]
            ],
            old_items,
        )
        self.assertTrue(
            all(
                row["origem_item_id"]
                for row in self.rows(s.coleta_item)
                if row["execucao_id"] == resumed["execucao_id"]
            )
        )

    def test_second_worker_cannot_publish_while_sample_lock_is_owned(self):
        with self.engine.connect() as connection:
            connection.execute(
                sa.text("SELECT pg_advisory_lock(:key)"), {"key": SAMPLE_LOCK}
            )
            connection.commit()
            try:
                with self.assertRaisesRegex(CollectionError, "Já existe"):
                    self.run_sample()
                self.assertEqual(len(self.rows(s.coleta_execucao)), 0)
            finally:
                connection.execute(
                    sa.text("SELECT pg_advisory_unlock(:key)"), {"key": SAMPLE_LOCK}
                )
                connection.commit()

    def test_explicit_resume_recovers_an_orphan_and_keeps_original_attempt(self):
        with self.engine.connect() as connection:
            store = CollectionStore(connection)
            store.acquire()
            try:
                from dataclasses import asdict

                store.start_execution(
                    {"perfil": "amostra-v1", "escopo": asdict(self.config)},
                    "teste-origem",
                )
                plan = store.plan(
                    [
                        ("legislatura", 57),
                        ("amostra_proposicao", 10),
                        ("amostra_votacao", "20-1"),
                    ]
                )
                store.start_item(plan[0][0])
                request = store.request_start(API_ROOT + "legislaturas/57")
                origin = store.execution_id
            finally:
                store.release()
        self.assertEqual(self.run_sample(origin=origin)["status"], "sucesso")
        self.assertEqual(
            next(r for r in self.rows(s.coleta_execucao) if r["id"] == origin)[
                "status"
            ],
            "interrompida",
        )
        self.assertEqual(
            next(r for r in self.rows(s.coleta_requisicao) if r["id"] == request)[
                "status"
            ],
            "interrompida",
        )
        self.assertTrue(
            any(r["codigo"] == "execucao_orfa" for r in self.rows(s.coleta_ocorrencia))
        )


if __name__ == "__main__":
    unittest.main()
