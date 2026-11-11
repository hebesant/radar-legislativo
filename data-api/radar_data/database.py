"""Conexão explícita ao PostgreSQL, sem criar ou alterar tabelas ao iniciar."""

import os

import sqlalchemy as sa
from sqlalchemy.engine import URL, Engine, make_url
from sqlalchemy.pool import NullPool


def database_url(value: str | None = None) -> URL:
    """Aceita URLs PostgreSQL e exige configuração, sem fallback local implícito."""
    raw = value if value is not None else os.environ.get("DATABASE_URL")
    if not raw:
        raise ValueError("Defina DATABASE_URL para o banco PostgreSQL de destino.")
    try:
        url = make_url(raw)
    except (sa.exc.ArgumentError, ValueError):
        raise ValueError("DATABASE_URL não é uma URL PostgreSQL válida.") from None
    if url.drivername not in {"postgres", "postgresql", "postgresql+psycopg"}:
        raise ValueError("O módulo de dados exige PostgreSQL com o driver psycopg.")
    if not url.database:
        raise ValueError("Informe o nome do banco de destino em DATABASE_URL.")
    return url.set(drivername="postgresql+psycopg")


def create_database_engine(value: str | None = None) -> Engine:
    """Cria sessões em UTC; cada conexão tem seu próprio ciclo de vida."""
    return sa.create_engine(
        database_url(value),
        connect_args={"options": "-c timezone=UTC"},
        poolclass=NullPool,
        hide_parameters=True,
    )
