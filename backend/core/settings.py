"""
Configurações do backend Django do Radar Legislativo.

Todos os valores sensíveis ou dependentes de ambiente vêm de variáveis de
ambiente. Os padrões atendem ao desenvolvimento local; em produção defina
DJANGO_DEBUG=false, DJANGO_SECRET_KEY, DJANGO_ALLOWED_HOSTS e DATABASE_URL.

As tabelas legislativas pertencem ao módulo data-api (Alembic). O Django apenas
as lê, pelos models não gerenciados do app `legislativo`, e administra somente
suas próprias tabelas (autenticação, sessões, admin).
"""

import os
from datetime import timedelta
from pathlib import Path

import dj_database_url
from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent


def env_bool(nome: str, padrao: bool) -> bool:
    valor = os.environ.get(nome)
    if valor is None or valor.strip() == "":
        return padrao
    normalizado = valor.strip().lower()
    if normalizado in {"1", "true", "t", "yes", "sim", "on"}:
        return True
    if normalizado in {"0", "false", "f", "no", "nao", "não", "off"}:
        return False
    raise ImproperlyConfigured(f"Valor booleano inválido em {nome}: {valor!r}")


def env_list(nome: str, padrao: list[str]) -> list[str]:
    valor = os.environ.get(nome)
    if valor is None or valor.strip() == "":
        return padrao
    return [item.strip() for item in valor.split(",") if item.strip()]


def env_int(nome: str, padrao: int) -> int:
    valor = os.environ.get(nome)
    if valor is None or valor.strip() == "":
        return padrao
    try:
        return int(valor)
    except ValueError as exc:
        raise ImproperlyConfigured(f"Valor inteiro inválido em {nome}: {valor!r}") from exc


# ---------------------------------------------------------------------------
# Segurança
# ---------------------------------------------------------------------------

DEBUG = env_bool("DJANGO_DEBUG", True)

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "")
if not SECRET_KEY:
    if not DEBUG:
        raise ImproperlyConfigured("Defina DJANGO_SECRET_KEY quando DJANGO_DEBUG=false.")
    # Chave apenas para desenvolvimento local; nunca usada com DEBUG desligado.
    SECRET_KEY = "django-insecure-dev-only-radar-legislativo"

ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS", ["localhost", "127.0.0.1", "0.0.0.0"])

CSRF_TRUSTED_ORIGINS = env_list("DJANGO_CSRF_TRUSTED_ORIGINS", [])


# ---------------------------------------------------------------------------
# Aplicações
# ---------------------------------------------------------------------------

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Terceiros
    "corsheaders",
    "rest_framework",
    "django_filters",
    "drf_spectacular",
    # Projeto
    "legislativo",
    "contas",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "core.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "core.wsgi.application"


# ---------------------------------------------------------------------------
# Banco de dados
# ---------------------------------------------------------------------------
# O esquema legislativo é PostgreSQL (JSONB, TIMESTAMPTZ, CHECKs). Não há
# fallback para SQLite: a URL precisa ser informada explicitamente.

DATABASE_URL = os.environ.get("DATABASE_URL", "")
if not DATABASE_URL:
    raise ImproperlyConfigured(
        "Defina DATABASE_URL (postgresql://usuario:senha@host:porta/banco)."
    )

DATABASES = {
    "default": dj_database_url.parse(
        DATABASE_URL,
        conn_max_age=env_int("DJANGO_DB_CONN_MAX_AGE", 600),
        conn_health_checks=True,
    )
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


# ---------------------------------------------------------------------------
# Autenticação
# ---------------------------------------------------------------------------

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# Quando verdadeiro, os endpoints de dados legislativos dispensam autenticação.
# Mesmo assim continuam somente leitura.
API_LEITURA_PUBLICA = env_bool("API_LEITURA_PUBLICA", False)

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=env_int("JWT_ACCESS_MINUTOS", 30)),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=env_int("JWT_REFRESH_DIAS", 1)),
    "AUTH_HEADER_TYPES": ("Bearer",),
}


# ---------------------------------------------------------------------------
# Django REST Framework e OpenAPI
# ---------------------------------------------------------------------------

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework_simplejwt.authentication.JWTAuthentication",
        "rest_framework.authentication.SessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "core.permissoes.LeituraLegislativa",
    ],
    "DEFAULT_RENDERER_CLASSES": [
        "rest_framework.renderers.JSONRenderer",
        *(["rest_framework.renderers.BrowsableAPIRenderer"] if DEBUG else []),
    ],
    "DEFAULT_FILTER_BACKENDS": [
        "django_filters.rest_framework.DjangoFilterBackend",
        "rest_framework.filters.OrderingFilter",
    ],
    "DEFAULT_PAGINATION_CLASS": "core.paginacao.PaginacaoPadrao",
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "EXCEPTION_HANDLER": "core.erros.tratador_de_excecoes",
    "UNAUTHENTICATED_USER": "django.contrib.auth.models.AnonymousUser",
}

SPECTACULAR_SETTINGS = {
    "TITLE": "Radar Legislativo — API",
    "DESCRIPTION": (
        "API somente leitura sobre os dados abertos da Câmara dos Deputados "
        "coletados pelo módulo data-api.\n\n"
        "Regras do contrato de dados:\n"
        "- Histórico parlamentar e votos retornam apenas registros correntes "
        "(`ativo = true`).\n"
        "- Campos `*_original` preservam o texto recebido da Câmara; o instante "
        "UTC correspondente é nulo quando o fuso da fonte não foi confirmado.\n"
        "- `ano = 0` é preservado como recebido (proposições acessórias) e não "
        "representa um ano convencional.\n"
        "- `aprovacao` nula não significa rejeição.\n"
        "- Objetos possíveis de uma votação são candidatos, não o objeto "
        "confirmado; proposições afetadas são uma associação distinta."
    ),
    "VERSION": "0.1.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "COMPONENT_SPLIT_REQUEST": True,
    "SCHEMA_PATH_PREFIX": r"/api",
}


# ---------------------------------------------------------------------------
# CORS (frontend Vite em desenvolvimento)
# ---------------------------------------------------------------------------

CORS_ALLOWED_ORIGINS = env_list(
    "CORS_ALLOWED_ORIGINS", ["http://localhost:5173", "http://127.0.0.1:5173"]
)


# ---------------------------------------------------------------------------
# Internacionalização
# ---------------------------------------------------------------------------

LANGUAGE_CODE = "pt-br"

# Conexões e serialização em UTC, conforme a política de datas do data-api.
TIME_ZONE = "UTC"

USE_I18N = True

USE_TZ = True


# ---------------------------------------------------------------------------
# Arquivos estáticos
# ---------------------------------------------------------------------------

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"


# ---------------------------------------------------------------------------
# E-mail
# ---------------------------------------------------------------------------

MAILERS = {
    "default": {
        "BACKEND": "django.core.mail.backends.console.EmailBackend",
    },
}
