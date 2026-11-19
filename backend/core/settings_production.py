"""Configuração do backend servido pelo proxy privado do Compose de produção."""

import os
from urllib.parse import quote

from django.core.exceptions import ImproperlyConfigured

# Os serviços recebem somente sua própria senha, sem montar URLs no shell.
if not os.environ.get("DATABASE_URL"):
    password = os.environ.get("RADAR_DB_PASSWORD", "")
    if len(password) < 24:
        raise ImproperlyConfigured(
            "Defina RADAR_DB_PASSWORD com pelo menos 24 caracteres."
        )
    user = os.environ.get("RADAR_DB_USER", "radar_api")
    host = os.environ.get("RADAR_DB_HOST", "postgres")
    port = int(os.environ.get("RADAR_DB_PORT", "5432"))
    name = os.environ.get("RADAR_DB_NAME", "radar_db")
    os.environ["DATABASE_URL"] = (
        f"postgresql://{quote(user, safe='')}:{quote(password, safe='')}"
        f"@{host}:{port}/{quote(name, safe='')}"
    )
os.environ.setdefault("DJANGO_DEBUG", "false")

from .settings import *

if DEBUG:
    raise ImproperlyConfigured("Produção não permite DJANGO_DEBUG=true.")
if len(SECRET_KEY) < 50 or SECRET_KEY.startswith("django-insecure"):
    raise ImproperlyConfigured(
        "Defina DJANGO_SECRET_KEY exclusiva com pelo menos 50 caracteres."
    )
if not os.environ.get("DJANGO_ALLOWED_HOSTS") or "*" in ALLOWED_HOSTS:
    raise ImproperlyConfigured("Defina DJANGO_ALLOWED_HOSTS explicitamente, sem '*'.")

DATABASES["default"]["OPTIONS"] = {"options": "-c search_path=radar_app,public"}
MIDDLEWARE = [*MIDDLEWARE]
MIDDLEWARE.insert(1, "whitenoise.middleware.WhiteNoiseMiddleware")
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"
    },
}
STATIC_URL = "/static/"
# Somente o frontend/proxy privado pode alcançar o backend nesta implantação.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
# Ativar HSTS após validar domínio/HTTPS, evitando prender um domínio mal configurado.
SECURE_HSTS_SECONDS = env_int("DJANGO_SECURE_HSTS_SECONDS", 0)
CORS_ALLOWED_ORIGINS = []
# Nenhum fluxo atual envia e-mails. Exigir um mailer real antes de habilitar essa função.
# Lista vazia gera mail.W001 no check, em vez de imprimir mensagens/senhas em logs.
MAILERS = {}
