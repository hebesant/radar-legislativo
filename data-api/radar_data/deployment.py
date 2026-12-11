"""Preparação explícita e verificável do banco dedicado do Radar."""

import argparse
import json
import os
import sys
from pathlib import Path

import psycopg
import sqlalchemy as sa
from alembic import command
from alembic.config import Config
from psycopg import sql

from radar_data.database import create_database_engine
from radar_data.migration_scope import VERSION_TABLE
from radar_data.schema import metadata

ROLES = {
    "migration": "radar_migracao",
    "collector": "radar_coletor",
    "api": "radar_api",
    "django_migration": "radar_django_migracao",
}
PASSWORDS = {
    "admin": "RADAR_DB_ADMIN_PASSWORD",
    "migration": "RADAR_DB_MIGRATION_PASSWORD",
    "collector": "RADAR_DB_COLLECTOR_PASSWORD",
    "api": "RADAR_DB_API_PASSWORD",
    "django_migration": "RADAR_DB_DJANGO_MIGRATION_PASSWORD",
}
ROLE_MARKER = "radar-legislativo:deployment:v1"


def connection_url(kind):
    password = os.environ.get(PASSWORDS[kind], "")
    if len(password) < 24:
        raise ValueError(f"Defina {PASSWORDS[kind]} com pelo menos 24 caracteres.")
    return sa.URL.create(
        "postgresql+psycopg",
        username="radar_admin" if kind == "admin" else ROLES[kind],
        password=password,
        host=os.environ.get("RADAR_DB_HOST", "postgres"),
        port=int(os.environ.get("RADAR_DB_PORT", "5432")),
        database=os.environ.get("RADAR_DB_NAME", "radar_db"),
    )


def engine_for(kind):
    return create_database_engine(
        connection_url(kind).render_as_string(hide_password=False)
    )


def execute(connection, statement, *identifiers):
    statement = sql.SQL(statement).format(*(sql.Identifier(v) for v in identifiers))
    connection.exec_driver_sql(statement.as_string())


def provision(engine):
    """Cria contas do banco dedicado; não assume propriedade de objetos existentes."""
    secrets = [connection_url(kind).password for kind in PASSWORDS]
    if len(set(secrets)) != len(secrets):
        raise ValueError("As cinco senhas precisam ser diferentes.")
    with engine.begin() as c:
        c.execute(sa.text("SELECT pg_advisory_xact_lock(1846362201)"))
        existing = c.execute(
            sa.text(
                "SELECT rolname, shobj_description(oid, 'pg_authid') AS marker "
                "FROM pg_roles WHERE rolname IN :names"
            ).bindparams(sa.bindparam("names", expanding=True)),
            {"names": list(ROLES.values())},
        ).all()
        if any(row.marker != ROLE_MARKER for row in existing):
            raise ValueError(
                "Conta já existente sem identificação do Radar; revise antes de continuar."
            )
        names = {row.rolname for row in existing}
        for kind, role in ROLES.items():
            if role not in names:
                execute(c, "CREATE ROLE {} NOLOGIN", role)
                execute(
                    c, "COMMENT ON ROLE {} IS 'radar-legislativo:deployment:v1'", role
                )
            # Senhas não são interpoladas pelo shell nem mostradas em mensagens de erro.
            with c.connection.driver_connection.cursor() as cursor:
                cursor.execute(
                    sql.SQL(
                        "ALTER ROLE {} LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE "
                        "NOREPLICATION NOBYPASSRLS PASSWORD {}"
                    ).format(
                        sql.Identifier(role), sql.Literal(connection_url(kind).password)
                    )
                )
            memberships = c.scalar(
                sa.text(
                    "SELECT count(*) FROM pg_auth_members WHERE member = (SELECT oid FROM pg_roles WHERE rolname=:role)"
                ),
                {"role": role},
            )
            if memberships:
                raise ValueError(
                    "Conta do Radar possui associações inesperadas a outros papéis."
                )
        database = c.scalar(sa.text("SELECT current_database()"))
        execute(c, "REVOKE ALL ON DATABASE {} FROM PUBLIC", database)
        c.exec_driver_sql("REVOKE ALL ON SCHEMA public FROM PUBLIC")
        for role in ROLES.values():
            execute(c, "GRANT CONNECT ON DATABASE {} TO {}", database, role)
            execute(c, "REVOKE ALL ON SCHEMA public FROM {}", role)
            execute(c, "GRANT USAGE ON SCHEMA public TO {}", role)
        execute(c, "GRANT CREATE ON SCHEMA public TO {}", ROLES["migration"])
        # Django administra somente radar_app; os dados legislativos seguem no public.
        app_owner = c.scalar(
            sa.text(
                "SELECT pg_get_userbyid(nspowner) FROM pg_namespace WHERE nspname='radar_app'"
            )
        )
        if app_owner is not None and app_owner != ROLES["django_migration"]:
            raise ValueError("O schema radar_app já existe com outro proprietário.")
        if app_owner is None:
            execute(
                c, "CREATE SCHEMA radar_app AUTHORIZATION {}", ROLES["django_migration"]
            )
        c.exec_driver_sql("REVOKE ALL ON SCHEMA radar_app FROM PUBLIC")
        execute(c, "GRANT USAGE ON SCHEMA radar_app TO {}", ROLES["api"])
        execute(
            c,
            "GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA radar_app TO {}",
            ROLES["api"],
        )
        execute(
            c,
            "GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA radar_app TO {}",
            ROLES["api"],
        )
        execute(
            c,
            "ALTER DEFAULT PRIVILEGES FOR ROLE {} IN SCHEMA radar_app GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO {}",
            ROLES["django_migration"],
            ROLES["api"],
        )
        execute(
            c,
            "ALTER DEFAULT PRIVILEGES FOR ROLE {} IN SCHEMA radar_app GRANT USAGE, SELECT ON SEQUENCES TO {}",
            ROLES["django_migration"],
            ROLES["api"],
        )
        if c.scalar(sa.text("SELECT to_regclass('radar_app.django_migrations')")):
            execute(
                c,
                "REVOKE ALL ON TABLE radar_app.django_migrations FROM {}",
                ROLES["api"],
            )
            execute(
                c,
                "GRANT SELECT ON TABLE radar_app.django_migrations TO {}",
                ROLES["api"],
            )
        # Não conceder leitura genérica no public: tabelas futuras podem ser operacionais.


def grant_tables(c):
    """Lista explícita: nunca conceder acesso a tabelas futuras ou do Django por acidente."""
    for table in metadata.sorted_tables:
        execute(c, "REVOKE ALL ON TABLE public.{} FROM PUBLIC", table.name)
        for role in [ROLES["collector"], ROLES["api"]]:
            execute(c, "REVOKE ALL ON TABLE public.{} FROM {}", table.name, role)
        execute(
            c,
            "GRANT SELECT, INSERT, UPDATE ON TABLE public.{} TO {}",
            table.name,
            ROLES["collector"],
        )
        if not table.name.startswith("coleta_"):
            execute(
                c, "GRANT SELECT ON TABLE public.{} TO {}", table.name, ROLES["api"]
            )
        for column in table.columns:
            if column.identity is None:
                continue
            sequence = c.scalar(
                sa.text("SELECT pg_get_serial_sequence(:table, :column)"),
                {"table": f"public.{table.name}", "column": column.name},
            )
            if sequence is None:
                raise ValueError("Sequência de identidade não encontrada.")
            # O nome é obtido do catálogo do servidor, convertido para regclass por parâmetro.
            seqname = c.scalar(
                sa.text(
                    "SELECT relname FROM pg_class WHERE oid=CAST(:name AS regclass)"
                ),
                {"name": sequence},
            )
            execute(c, "REVOKE ALL ON SEQUENCE public.{} FROM PUBLIC", seqname)
            execute(
                c, "REVOKE ALL ON SEQUENCE public.{} FROM {}", seqname, ROLES["api"]
            )
            execute(
                c,
                "REVOKE ALL ON SEQUENCE public.{} FROM {}",
                seqname,
                ROLES["collector"],
            )
            execute(
                c,
                "GRANT USAGE, SELECT ON SEQUENCE public.{} TO {}",
                seqname,
                ROLES["collector"],
            )
    execute(c, "REVOKE ALL ON TABLE public.{} FROM PUBLIC", VERSION_TABLE)
    for role in [ROLES["collector"], ROLES["api"]]:
        execute(c, "REVOKE ALL ON TABLE public.{} FROM {}", VERSION_TABLE, role)
    execute(
        c, "GRANT SELECT ON TABLE public.{} TO {}", VERSION_TABLE, ROLES["collector"]
    )


def migrate(engine):
    with engine.begin() as c:
        if c.scalar(sa.text("SELECT current_user")) != ROLES["migration"]:
            raise ValueError("Aplique migrations com a conta radar_migracao.")
        c.execute(sa.text("SELECT pg_advisory_xact_lock(1846362201)"))
        # Mesmo lock da amostra: uma migration não pode concorrer com publicação de dados.
        from radar_data.collection_store import SAMPLE_LOCK

        if not c.scalar(
            sa.text("SELECT pg_try_advisory_xact_lock(:key)"), {"key": SAMPLE_LOCK}
        ):
            raise ValueError("Há uma coleta em andamento; finalize-a antes de migrar.")
        config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
        config.attributes["connection"] = c
        command.upgrade(config, "head")
        grant_tables(c)


def verify(engine):
    with engine.connect() as c:
        if c.scalar(sa.text("SELECT current_user")) != ROLES["collector"]:
            raise ValueError("A verificação deve utilizar a conta do coletor.")
        revision = c.scalar(sa.text(f"SELECT version_num FROM {VERSION_TABLE}"))
        if revision != "0001":
            raise ValueError("Revisão do esquema incompatível com o coletor atual.")
        for table in metadata.sorted_tables:
            for privilege in ["SELECT", "INSERT", "UPDATE"]:
                if not c.scalar(
                    sa.text(
                        "SELECT has_table_privilege(current_user,:table,:privilege)"
                    ),
                    {"table": f"public.{table.name}", "privilege": privilege},
                ):
                    raise ValueError("O coletor não tem as permissões necessárias.")
            if c.scalar(
                sa.text(
                    "SELECT has_table_privilege(current_user,:table,'DELETE,TRUNCATE,TRIGGER,REFERENCES')"
                ),
                {"table": f"public.{table.name}"},
            ):
                raise ValueError("O coletor possui privilégios excessivos.")
        if c.scalar(
            sa.text("SELECT has_schema_privilege(current_user,'public','CREATE')")
        ):
            raise ValueError("O coletor não deve criar objetos.")
        return {
            "status": "pronto",
            "revisao": revision,
            "tabelas": len(metadata.tables),
        }


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Operação manual do banco dedicado do Radar"
    )
    parser.add_argument(
        "operation", choices=["provisionar", "migrar", "verificar", "coletar", "historico"]
    )
    args, extra = parser.parse_known_args(argv)
    if args.operation not in {"coletar", "historico"} and extra:
        parser.error("Argumentos adicionais não são aceitos para esta operação.")
    engine = None
    try:
        if args.operation in {"coletar", "historico"}:
            from main import main as collect

            os.environ["DATABASE_URL"] = connection_url("collector").render_as_string(
                hide_password=False
            )
            mode = "amostra" if args.operation == "coletar" else "historico"
            return collect([mode, *extra])
        kind = {
            "provisionar": "admin",
            "migrar": "migration",
            "verificar": "collector",
        }[args.operation]
        engine = engine_for(kind)
        if args.operation == "provisionar":
            provision(engine)
        elif args.operation == "migrar":
            migrate(engine)
        else:
            print(json.dumps(verify(engine), ensure_ascii=False))
            return 0
        print(json.dumps({"status": "sucesso", "operacao": args.operation}))
        return 0
    except ValueError as error:
        print(str(error), file=sys.stderr)
        return 2
    except (sa.exc.SQLAlchemyError, psycopg.Error):
        print(
            "Falha de banco; confira serviço, credenciais, propriedade e permissões. Nenhuma senha é exibida.",
            file=sys.stderr,
        )
        return 2
    finally:
        if engine is not None:
            engine.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
