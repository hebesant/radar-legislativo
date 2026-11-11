"""Configurações dos testes.

Usa RADAR_TEST_DATABASE_URL quando definida (PostgreSQL descartável, como no
data-api); caso contrário, SQLite em memória. A DATABASE_URL do ambiente é
ignorada de propósito, para nunca apontar os testes para o banco do grupo.

Nos testes, as tabelas legislativas são criadas pelo próprio Django a partir
dos models (ver conftest.py). O contrato com o esquema real do data-api é
verificado em tests/test_contrato_esquema.py.
"""

import os

os.environ["DATABASE_URL"] = os.environ.get("RADAR_TEST_DATABASE_URL") or "sqlite://:memory:"
os.environ.setdefault("DJANGO_DEBUG", "false")
os.environ.setdefault("DJANGO_SECRET_KEY", "chave-apenas-para-testes-do-radar-legislativo")

from .settings import *  # noqa: E402,F403

API_LEITURA_PUBLICA = False
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
