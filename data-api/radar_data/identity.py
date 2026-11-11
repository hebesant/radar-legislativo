"""Identidade determinística e conversão conservadora dos valores da fonte."""

import hashlib
import json
import re
from collections import Counter
from datetime import UTC, datetime
from urllib.parse import urlsplit

API_ROOT = "https://dadosabertos.camara.leg.br/api/v2/"


class CollectionError(Exception):
    def __init__(self, code, message, *, status="inconsistente", details=None):
        super().__init__(message)
        self.code = code
        self.status = status
        self.details = details or {}


def canonical(value):
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    )


def task_key(resource, key, parameters):
    payload = {"recurso": resource, "chave_recurso": str(key), "parametros": parameters}
    return "v1:" + hashlib.sha256(canonical(payload).encode()).hexdigest()


def lock_key(namespace):
    return int.from_bytes(
        hashlib.sha256(namespace.encode()).digest()[:8], "big", signed=True
    )


def source_keys(rows):
    """Preserva a multiplicidade sem depender da posição geral da resposta."""
    occurrences = Counter()
    for row in rows:
        digest = hashlib.sha256(canonical(row).encode()).hexdigest()
        occurrences[digest] += 1
        yield f"fonte:v1:{digest}:{occurrences[digest]}", row


def integer(value, field, *, optional=False):
    if value is None and optional:
        return None
    if isinstance(value, bool) or not re.fullmatch(r"-?\d+", str(value)):
        raise CollectionError("inteiro_invalido", f"Valor inteiro inválido em {field}.")
    return int(value)


def boolean(value, field, *, optional=False):
    if value is None and optional:
        return None
    if isinstance(value, (int, str, bool)) and value in (0, 1, "0", "1", False, True):
        return str(value) in {"1", "True"}
    raise CollectionError("booleano_invalido", f"Indicador inválido em {field}.")


def text(value, field, *, optional=False):
    if value is None and optional:
        return None
    if not isinstance(value, str):
        raise CollectionError(
            "texto_invalido", f"Texto ausente ou inválido em {field}."
        )
    return value


def timestamp(value, field, *, optional=False):
    original = text(value, field, optional=optional)
    if original is None:
        return None, None
    try:
        parsed = datetime.fromisoformat(original)
    except ValueError as error:
        raise CollectionError("data_invalida", f"Data inválida em {field}.") from error
    # Não interpretar datas sem offset como UTC ou horário de Brasília.
    instant = parsed.astimezone(UTC) if parsed.utcoffset() is not None else None
    return instant, original


def uri_id(value, resource):
    if value is None:
        return None
    if not isinstance(value, str):
        raise CollectionError("uri_invalida", "URI da fonte inválida.")
    parsed = urlsplit(value)
    match = re.fullmatch(rf"/api/v2/{re.escape(resource)}/(\d+)", parsed.path)
    if (
        parsed.scheme != "https"
        or parsed.netloc != "dadosabertos.camara.leg.br"
        or parsed.query
        or parsed.fragment
        or not match
    ):
        raise CollectionError("uri_invalida", f"URI incompatível com {resource}.")
    return int(match.group(1))


def object_value(value, field):
    if not isinstance(value, dict):
        raise CollectionError("objeto_invalido", f"Objeto inválido em {field}.")
    return value


def list_value(value, field):
    if not isinstance(value, list) or any(not isinstance(row, dict) for row in value):
        raise CollectionError(
            "lista_invalida", f"Lista incompleta ou inválida em {field}."
        )
    return value
