"""Migrations exclusivamente PostgreSQL, sem administrar tabelas do Django."""

from logging.config import fileConfig

from alembic import context
from radar_data.database import create_database_engine, database_url
from radar_data.migration_scope import VERSION_TABLE, include_name
from radar_data.schema import metadata

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name, disable_existing_loggers=False)

options = {
    "target_metadata": metadata,
    "version_table": VERSION_TABLE,
    "include_name": include_name,
    "compare_type": True,
    "compare_server_default": True,
}


def run_migrations_offline():
    context.configure(
        url=database_url(),
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        **options,
    )
    with context.begin_transaction():
        context.run_migrations()


def apply_migrations(connection):
    if connection.dialect.name != "postgresql":
        raise ValueError("As migrations de dados exigem PostgreSQL.")
    context.configure(connection=connection, **options)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():
    connection = config.attributes.get("connection")
    if connection is not None:
        apply_migrations(connection)
        return
    engine = create_database_engine()
    try:
        with engine.connect() as connection:
            apply_migrations(connection)
    finally:
        engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
