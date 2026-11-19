"""Privilégios reais em PostgreSQL descartável, nunca no banco do grupo."""

import asyncio
import os
import unittest
from unittest.mock import patch

import httpx
import sqlalchemy as sa
from radar_data import deployment as d
from radar_data.collection_store import SAMPLE_LOCK
from radar_data.database import create_database_engine, database_url
from radar_data.sample import SampleConfig, run_sample
from test_sample_collector import FixtureAPI

TEST_URL = os.environ.get("RADAR_TEST_DATABASE_URL")


class DeploymentConfigurationTests(unittest.TestCase):
    def test_requires_explicit_strong_password(self):
        with (
            patch.dict(os.environ, {}, clear=True),
            self.assertRaisesRegex(ValueError, "RADAR_DB_COLLECTOR_PASSWORD"),
        ):
            d.connection_url("collector")

    def test_password_is_encoded_as_data(self):
        secret = "somente-teste:@/%'com-mais-de-24-caracteres"
        with patch.dict(os.environ, {"RADAR_DB_COLLECTOR_PASSWORD": secret}):
            url = d.connection_url("collector")
            self.assertEqual(
                database_url(url.render_as_string(hide_password=False)).password, secret
            )


@unittest.skipUnless(
    TEST_URL, "Defina RADAR_TEST_DATABASE_URL para PostgreSQL descartável."
)
class DeploymentPostgreSQLTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        url = database_url(TEST_URL)
        if not (url.database or "").startswith("radar_schema_test"):
            raise ValueError("Use somente um banco descartável radar_schema_test*.")
        cls.admin = create_database_engine(TEST_URL)
        cls.database = url.database + "_roles"
        with cls.admin.connect().execution_options(isolation_level="AUTOCOMMIT") as c:
            roles = c.execute(
                sa.text(
                    "SELECT rolname FROM pg_roles WHERE rolname IN :names"
                ).bindparams(sa.bindparam("names", expanding=True)),
                {"names": list(d.ROLES.values())},
            ).all()
            if roles:
                cls.admin.dispose()
                raise ValueError(
                    "O cluster já contém contas do Radar; use um cluster descartável exclusivo."
                )
            # Recusar banco já existente: nunca apagar outro banco para iniciar testes.
            d.execute(c, "CREATE DATABASE {}", cls.database)
        cls.environment = patch.dict(
            os.environ,
            {
                "RADAR_DB_HOST": url.host,
                "RADAR_DB_PORT": str(url.port or 5432),
                "RADAR_DB_NAME": cls.database,
                "RADAR_DB_ADMIN_PASSWORD": "admin-only-configuration-20261119",
                "RADAR_DB_MIGRATION_PASSWORD": "migration-only-configuration-20261119",
                "RADAR_DB_COLLECTOR_PASSWORD": "collector-only-configuration-20261119",
                "RADAR_DB_API_PASSWORD": "api-only-configuration-20261119",
                "RADAR_DB_DJANGO_MIGRATION_PASSWORD": "django-migration-only-configuration-20261119",
            },
        )
        cls.environment.start()
        cls.owner = create_database_engine(
            url.set(database=cls.database).render_as_string(hide_password=False)
        )
        try:
            d.provision(cls.owner)
            cls.migration = d.engine_for("migration")
            cls.collector = d.engine_for("collector")
            cls.api = d.engine_for("api")
            cls.django_migration = d.engine_for("django_migration")
            d.migrate(cls.migration)
            cls.result = asyncio.run(
                run_sample(
                    cls.collector,
                    SampleConfig(
                        propositions=(10,),
                        votings=("20-1",),
                        legislatures=(57,),
                        interval=0,
                    ),
                    transport=httpx.MockTransport(FixtureAPI()),
                )
            )
        except BaseException:
            cls.tearDownClass()
            raise

    @classmethod
    def tearDownClass(cls):
        for name in ["migration", "django_migration", "collector", "api", "owner"]:
            engine = getattr(cls, name, None)
            if engine is not None:
                engine.dispose()
        with cls.admin.connect().execution_options(isolation_level="AUTOCOMMIT") as c:
            d.execute(c, "DROP DATABASE {}", cls.database)
            # Contas fixas criadas somente no cluster descartável dos testes.
            for role in d.ROLES.values():
                d.execute(c, "DROP ROLE IF EXISTS {}", role)
        cls.admin.dispose()
        cls.environment.stop()

    def denied(self, engine, statement):
        with engine.begin() as c, self.assertRaises(sa.exc.DBAPIError):
            c.exec_driver_sql(statement)
            self.fail("O servidor aceitou uma operação proibida.")

    def test_collector_runs_without_ddl_or_delete(self):
        self.assertEqual(self.result["status"], "sucesso")
        self.assertEqual(d.verify(self.collector)["status"], "pronto")
        for statement in [
            "CREATE TABLE public.proibida (id int)",
            "ALTER TABLE public.proposicao ADD COLUMN proibida int",
            "DELETE FROM public.voto",
            "TRUNCATE public.voto",
            "UPDATE public.radar_alembic_version SET version_num='outra'",
            "SET ROLE radar_migracao",
        ]:
            with self.subTest(statement=statement):
                self.denied(self.collector, statement)

    def test_api_reads_domain_but_cannot_write_or_read_operations(self):
        with self.api.connect() as c:
            self.assertEqual(
                c.scalar(sa.text("SELECT count(*) FROM public.proposicao")), 2
            )
        for statement in [
            "SELECT * FROM public.coleta_requisicao",
            "SELECT * FROM public.coleta_execucao",
            "SELECT * FROM public.radar_alembic_version",
            "INSERT INTO public.legislatura (id) VALUES (999)",
            "UPDATE public.proposicao SET ementa='proibido'",
            "DELETE FROM public.voto",
            "CREATE TABLE public.proibida (id int)",
            "SET ROLE radar_migracao",
            "CREATE SCHEMA proibido",
        ]:
            with self.subTest(statement=statement):
                self.denied(self.api, statement)

    def test_migration_preserves_external_tables_and_default_is_private(self):
        with self.owner.begin() as c:
            c.exec_driver_sql("CREATE TABLE public.django_externa (id int)")
            c.exec_driver_sql("INSERT INTO public.django_externa VALUES (123)")
        d.migrate(self.migration)
        with self.owner.connect() as c:
            self.assertEqual(
                c.scalar(sa.text("SELECT id FROM public.django_externa")), 123
            )
        self.denied(
            self.migration, "ALTER TABLE public.django_externa ADD COLUMN proibida int"
        )
        self.denied(self.collector, "SELECT * FROM public.django_externa")
        self.denied(self.api, "SELECT * FROM public.django_externa")
        with self.migration.begin() as c:
            c.exec_driver_sql("CREATE TABLE public.futura (id int)")
        self.denied(self.api, "SELECT * FROM public.futura")
        self.denied(self.collector, "SELECT * FROM public.futura")

    def test_migration_refuses_to_run_while_collection_is_owned(self):
        with self.owner.connect() as c:
            c.execute(sa.text("SELECT pg_advisory_lock(:key)"), {"key": SAMPLE_LOCK})
            try:
                with self.assertRaisesRegex(ValueError, "coleta em andamento"):
                    d.migrate(self.migration)
            finally:
                c.execute(
                    sa.text("SELECT pg_advisory_unlock(:key)"), {"key": SAMPLE_LOCK}
                )

    def test_provision_is_repeatable_without_changing_data_or_ownership(self):
        d.provision(self.owner)
        d.migrate(self.migration)
        with self.owner.connect() as c:
            owner = c.scalar(
                sa.text(
                    "SELECT pg_get_userbyid(relowner) FROM pg_class WHERE oid='public.proposicao'::regclass"
                )
            )
            self.assertEqual(owner, d.ROLES["migration"])
            self.assertEqual(
                c.scalar(sa.text("SELECT count(*) FROM public.proposicao")), 2
            )
        self.assertEqual(d.verify(self.collector)["tabelas"], 19)

    def test_unrecognized_role_is_rejected(self):
        with self.owner.begin() as c:
            d.execute(c, "COMMENT ON ROLE {} IS 'outra-aplicacao'", d.ROLES["api"])
        try:
            with self.assertRaisesRegex(ValueError, "sem identificação"):
                d.provision(self.owner)
            with self.api.connect() as c:
                self.assertEqual(
                    c.scalar(sa.text("SELECT current_user")), d.ROLES["api"]
                )
        finally:
            with self.owner.begin() as c:
                d.execute(
                    c,
                    "COMMENT ON ROLE {} IS 'radar-legislativo:deployment:v1'",
                    d.ROLES["api"],
                )

    def test_django_schema_is_writable_only_by_its_accounts(self):
        with self.django_migration.begin() as c:
            c.exec_driver_sql(
                "CREATE TABLE radar_app.auth_demo (id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, nome text)"
            )
        with self.api.begin() as c:
            c.exec_driver_sql("INSERT INTO radar_app.auth_demo (nome) VALUES ('teste')")
            c.exec_driver_sql("UPDATE radar_app.auth_demo SET nome='alterado'")
            self.assertEqual(
                c.scalar(sa.text("SELECT nome FROM radar_app.auth_demo")), "alterado"
            )
            c.exec_driver_sql("DELETE FROM radar_app.auth_demo")
        self.denied(self.api, "ALTER TABLE radar_app.auth_demo ADD COLUMN proibida int")
        self.denied(self.collector, "SELECT * FROM radar_app.auth_demo")
        self.denied(
            self.migration, "ALTER TABLE radar_app.auth_demo ADD COLUMN proibida int"
        )
        self.denied(
            self.django_migration,
            "ALTER TABLE public.proposicao ADD COLUMN proibida int",
        )
        self.denied(self.django_migration, "CREATE TABLE public.proibida (id int)")

        with self.django_migration.begin() as c:
            c.exec_driver_sql("CREATE TABLE radar_app.django_migrations (id int)")
        d.provision(self.owner)
        self.denied(self.api, "DELETE FROM radar_app.django_migrations")
        with self.api.connect() as c:
            self.assertEqual(
                c.scalar(sa.text("SELECT count(*) FROM radar_app.django_migrations")), 0
            )
