"""Contrato do esquema e integração real com PostgreSQL descartável.

Os testes de integração exigem RADAR_TEST_DATABASE_URL apontando a um banco
exclusivo cujo nome comece por radar_schema_test. A migration é revertida em
um teste; nunca use aqui o banco compartilhado de desenvolvimento ou produção.
"""

import json
import os
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

import sqlalchemy as sa
from alembic import command
from alembic.config import Config
from radar_data import schema
from radar_data.database import create_database_engine, database_url
from radar_data.migration_scope import VERSION_TABLE

PROJECT = Path(__file__).resolve().parents[1]
CONTRACT = (
    PROJECT.parent / "docs/dados-coleta/Radar_Legislativo_2026-06-21T21_25_04.207Z.json"
)
TEST_URL = os.environ.get("RADAR_TEST_DATABASE_URL")


class ConnectionConfigurationTests(unittest.TestCase):
    def test_requires_explicit_postgresql_url_without_leaking_secrets(self):
        with (
            patch.dict(os.environ, {}, clear=True),
            self.assertRaisesRegex(ValueError, "Defina DATABASE_URL"),
        ):
            database_url()
        for value in [
            "sqlite:///local.db",
            "postgresql+psycopg2://localhost/db",
            "postgresql://localhost",
            "postgresql://usuario:senha@localhost:invalido/db",
        ]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                database_url(value)
        with self.assertRaises(ValueError) as error:
            database_url("senha-secreta-nao-e-url")
        self.assertNotIn("senha-secreta", str(error.exception))

    def test_uses_installed_psycopg_driver_and_keeps_encoded_credentials(self):
        url = database_url("postgres://usuario:p%40ss%25word@localhost/radar")
        self.assertEqual(url.drivername, "postgresql+psycopg")
        self.assertEqual(url.password, "p@ss%word")


@unittest.skipUnless(
    TEST_URL, "Defina RADAR_TEST_DATABASE_URL para PostgreSQL descartável."
)
class PostgreSQLSchemaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        url = database_url(TEST_URL)
        if not (url.database or "").startswith("radar_schema_test"):
            raise ValueError("Os testes exigem um banco exclusivo radar_schema_test*.")
        cls.engine = create_database_engine(TEST_URL)
        cls.config = Config(str(PROJECT / "alembic.ini"))
        with cls.engine.connect() as connection:
            cls.config.attributes["connection"] = connection
            command.upgrade(cls.config, "head")
        cls.config.attributes.pop("connection", None)

    @classmethod
    def tearDownClass(cls):
        cls.engine.dispose()

    def setUp(self):
        self.connection = self.engine.connect()
        self.transaction = self.connection.begin()
        self.addCleanup(self.connection.close)
        self.addCleanup(self.transaction.rollback)

    def insert(self, table, **values):
        return self.connection.execute(
            table.insert().values(**values).returning(table.c.id)
        ).scalar_one()

    def assert_rejected(self, statement):
        with (
            self.assertRaises(sa.exc.IntegrityError),
            self.connection.begin_nested(),
        ):
            self.connection.execute(statement)

    def proposition(self, identifier=1, **overrides):
        values = {
            "id": identifier,
            "sigla_tipo": "PRL",
            "numero": 1,
            "ano": 0,
            "ementa": "",
            "data_apresentacao_original": "2024-06-25T13:43",
        }
        values.update(overrides)
        return self.insert(schema.proposicao, **values)

    def execution(self, **overrides):
        values = {"tipo": "carga_inicial", "versao_coletor": "teste-local"}
        values.update(overrides)
        return self.insert(schema.coleta_execucao, **values)

    def item(self, execution_id, key="a", **overrides):
        values = {
            "execucao_id": execution_id,
            "recurso": "voto",
            "chave_recurso": "1-1",
            "chave_tarefa": "v1:" + key * 64,
        }
        values.update(overrides)
        return self.insert(schema.coleta_item, **values)

    def test_approved_contract_is_present_in_postgresql(self):
        contract = json.loads(CONTRACT.read_text())
        inspector = sa.inspect(self.connection)
        self.assertEqual(
            set(schema.metadata.tables), {t["name"] for t in contract["tables"]}
        )
        self.assertTrue(set(schema.metadata.tables) <= set(inspector.get_table_names()))
        fk_count = 0
        for expected in contract["tables"]:
            with self.subTest(table=expected["name"]):
                columns = {
                    c["name"]: c for c in inspector.get_columns(expected["name"])
                }
                self.assertEqual(set(columns), {f["name"] for f in expected["fields"]})
                for field in expected["fields"]:
                    actual = columns[field["name"]]
                    self.assertEqual(actual["nullable"], not field["notNull"])
                    self.assertEqual(bool(actual.get("identity")), field["increment"])
                    if field["type"] == "TIMESTAMPTZ":
                        self.assertTrue(actual["type"].timezone)
                indexes = {
                    i["name"]: i for i in inspector.get_indexes(expected["name"])
                }
                for index in expected["indices"]:
                    self.assertEqual(
                        indexes[index["name"]]["column_names"], index["fields"]
                    )
                    self.assertEqual(
                        bool(indexes[index["name"]]["unique"]), index["unique"]
                    )
                foreign_keys = inspector.get_foreign_keys(expected["name"])
                fk_count += len(foreign_keys)
                for foreign_key in foreign_keys:
                    self.assertEqual(foreign_key["options"]["ondelete"], "RESTRICT")
        self.assertEqual(fk_count, len(contract["relationships"]))

    def test_original_timestamp_is_preserved_and_confirmed_instant_is_utc(self):
        self.assertEqual(self.connection.scalar(sa.text("SHOW TIME ZONE")), "UTC")
        self.proposition()
        instant = datetime(2024, 6, 25, 13, 43, tzinfo=timezone(timedelta(hours=-3)))
        self.proposition(
            2,
            data_apresentacao=instant,
            data_apresentacao_original="2024-06-25T13:43-03:00",
        )
        rows = (
            self.connection.execute(
                sa.select(schema.proposicao).order_by(schema.proposicao.c.id)
            )
            .mappings()
            .all()
        )
        self.assertIsNone(rows[0]["data_apresentacao"])
        self.assertEqual(rows[0]["data_apresentacao_original"], "2024-06-25T13:43")
        self.assertEqual(rows[0]["ano"], 0)
        self.assertIsNone(rows[0]["cod_situacao"])
        self.assertEqual(rows[1]["data_apresentacao"].hour, 16)
        self.assertEqual(rows[1]["data_apresentacao"].utcoffset(), timedelta(0))
        self.assertEqual(
            rows[1]["data_apresentacao_original"], "2024-06-25T13:43-03:00"
        )

    def test_external_ids_are_required_and_internal_ids_are_generated(self):
        self.assert_rejected(
            sa.text("INSERT INTO parlamentar (nome) VALUES ('Sem ID')")
        )
        self.insert(schema.parlamentar, id=10, nome=None)
        self.insert(
            schema.legislatura, id=57, data_inicio="2023-02-01", data_fim="2027-01-31"
        )
        local_id = self.insert(
            schema.parlamentar_legislatura, parlamentar_id=10, legislatura_id=57
        )
        self.assertIsInstance(local_id, int)

    def test_associations_require_valid_targets_and_reject_duplicates(self):
        self.proposition()
        self.connection.execute(schema.tema.insert().values(cod=34))
        self.insert(schema.proposicao_tema, proposicao_id=1, cod_tema=34, relevancia=0)
        self.assert_rejected(
            schema.proposicao_tema.insert().values(
                proposicao_id=1, cod_tema=34, relevancia=0
            )
        )
        self.assert_rejected(
            schema.proposicao_tema.insert().values(
                proposicao_id=999, cod_tema=34, relevancia=0
            )
        )
        self.assert_rejected(
            schema.proposicao.delete().where(schema.proposicao.c.id == 1)
        )

    def test_votes_keep_unidentified_occurrences_but_not_duplicate_keys(self):
        self.insert(schema.votacao, id="1-1", data="2023-04-25", sigla_orgao="PLEN")
        values = {
            "votacao_id": "1-1",
            "tipo_voto": "Artigo 17",
            "data_registro_voto_original": "2023-04-25T21:13:47",
        }
        self.insert(schema.voto, **values, chave_coleta="sem-id:conteudo:1")
        self.insert(schema.voto, **values, chave_coleta="sem-id:conteudo:2")
        self.assert_rejected(
            schema.voto.insert().values(**values, chave_coleta="sem-id:conteudo:1")
        )
        self.assert_rejected(
            schema.voto.insert().values(**values, chave_coleta=" \t\n")
        )
        self.assert_rejected(
            schema.votacao.delete().where(schema.votacao.c.id == "1-1")
        )
        self.assertEqual(
            self.connection.scalar(sa.select(sa.func.count()).select_from(schema.voto)),
            2,
        )

    def test_json_effects_distinguish_missing_and_empty_and_reject_objects(self):
        self.insert(
            schema.votacao,
            id="1-1",
            data="2023-04-25",
            sigla_orgao="PLEN",
            efeitos_registrados=None,
        )
        self.insert(
            schema.votacao,
            id="1-2",
            data="2023-04-25",
            sigla_orgao="PLEN",
            efeitos_registrados=[],
        )
        self.assert_rejected(
            schema.votacao.insert().values(
                id="1-3", data="2023-04-25", sigla_orgao="PLEN", efeitos_registrados={}
            )
        )
        self.assert_rejected(
            schema.votacao.insert().values(
                id="1-4",
                data="2023-04-25",
                sigla_orgao="PLEN",
                efeitos_registrados=sa.text("'null'::jsonb"),
            )
        )
        self.assertTrue(
            self.connection.scalar(
                sa.select(schema.votacao.c.efeitos_registrados.is_(None)).where(
                    schema.votacao.c.id == "1-1"
                )
            )
        )
        self.assertEqual(
            self.connection.scalar(
                sa.select(schema.votacao.c.efeitos_registrados).where(
                    schema.votacao.c.id == "1-2"
                )
            ),
            [],
        )

    def test_calendar_and_collection_checks_are_enforced(self):
        self.assert_rejected(
            schema.legislatura.insert().values(
                id=1, data_inicio="2024-01-02", data_fim="2024-01-01"
            )
        )
        self.assert_rejected(
            schema.coleta_execucao.insert().values(
                tipo="carga_inicial", versao_coletor="teste", status="sucesso"
            )
        )
        self.assert_rejected(
            schema.coleta_execucao.insert().values(
                tipo="carga_inicial", versao_coletor="teste", parametros=[]
            )
        )
        execution_id = self.execution()
        item_id = self.item(execution_id)
        self.assert_rejected(
            schema.coleta_item.insert().values(
                execucao_id=execution_id,
                recurso="voto",
                chave_recurso="1-1",
                chave_tarefa="v1:" + "a" * 64,
            )
        )
        self.assert_rejected(
            schema.coleta_item.insert().values(
                execucao_id=execution_id,
                recurso="voto",
                chave_recurso="1-1",
                chave_tarefa="v1:" + "b" * 64,
                registros_inseridos=-1,
            )
        )
        request_id = self.insert(
            schema.coleta_requisicao,
            item_id=item_id,
            numero_tentativa=1,
            url="https://exemplo.invalid",
            status="respondida",
            status_http=200,
            corpo_resposta="<html>JSON inválido</html>",
        )
        self.assert_rejected(
            schema.coleta_requisicao.insert().values(
                item_id=item_id, numero_tentativa=1, url="https://exemplo.invalid"
            )
        )
        self.assert_rejected(
            schema.coleta_requisicao.insert().values(
                item_id=item_id,
                numero_tentativa=2,
                url="https://exemplo.invalid",
                utilizada_na_gravacao=True,
            )
        )
        self.assert_rejected(
            schema.coleta_ocorrencia.insert().values(
                execucao_id=execution_id,
                requisicao_id=request_id,
                nivel="erro",
                etapa="interpretacao",
                codigo="json_invalido",
                mensagem="Resposta não interpretável",
            )
        )

    def test_z_migration_roundtrip_preserves_unmanaged_application_tables(self):
        # Uma conexão independente evita misturar o DDL com o rollback por teste.
        with self.engine.connect() as connection:
            connection.execute(
                sa.text(
                    "CREATE TABLE django_schema_test_sentinel (id integer PRIMARY KEY, nome text)"
                )
            )
            connection.execute(
                sa.text(
                    "INSERT INTO django_schema_test_sentinel VALUES (1, 'preservado')"
                )
            )
            connection.commit()
            self.config.attributes["connection"] = connection
            try:
                command.check(self.config)
                command.downgrade(self.config, "base")
                connection.commit()
                self.assertEqual(
                    set(sa.inspect(connection).get_table_names()),
                    {"django_schema_test_sentinel", VERSION_TABLE},
                )
                connection.commit()
                command.upgrade(self.config, "head")
                connection.commit()
                command.upgrade(self.config, "head")
                command.check(self.config)
                self.assertEqual(
                    connection.scalar(
                        sa.text(
                            "SELECT nome FROM django_schema_test_sentinel WHERE id = 1"
                        )
                    ),
                    "preservado",
                )
            finally:
                connection.rollback()
                connection.execute(sa.text("DROP TABLE django_schema_test_sentinel"))
                connection.commit()
                self.config.attributes.pop("connection", None)


if __name__ == "__main__":
    unittest.main()
