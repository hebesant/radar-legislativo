"""HTTP sequencial, respostas auditadas, paginação e limites do modo amostra."""

import asyncio
import json
import random
import time
from datetime import UTC, datetime, timedelta
from email.utils import parsedate_to_datetime
from urllib.parse import parse_qs, urlencode, urljoin, urlsplit

import httpx

from radar_data.identity import (
    API_ROOT,
    CollectionError,
    canonical,
    list_value,
    object_value,
)

RETRYABLE = {408, 429, 500, 502, 503, 504}
HEADERS = {"content-type", "content-encoding", "etag", "last-modified", "retry-after"}


def retry_at(value, received_at):
    if not value:
        return None
    try:
        if value.isdigit():
            return received_at + timedelta(seconds=int(value))
        parsed = parsedate_to_datetime(value)
        return parsed.astimezone(UTC) if parsed.utcoffset() is not None else None
    except (TypeError, ValueError, OverflowError):
        return None


def no_duplicate_properties(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise CollectionError(
                "propriedade_repetida", "Resposta JSON tem propriedades repetidas."
            )
        result[key] = value
    return result


def reject_constant(value):
    raise ValueError(f"Constante JSON inválida: {value}")


class CamaraClient:
    def __init__(
        self,
        client,
        store,
        *,
        interval=1.0,
        max_requests=5000,
        max_seconds=7200,
        max_attempts=5,
        request_seconds=90,
    ):
        self.client = client
        self.store = store
        self.interval = interval
        self.max_requests = max_requests
        self.deadline = time.monotonic() + max_seconds
        self.max_attempts = max_attempts
        self.request_seconds = request_seconds
        self.requests = 0
        self.last_started = 0.0

    async def wait(self, seconds):
        if time.monotonic() + seconds >= self.deadline:
            raise CollectionError(
                "orcamento_tempo",
                "Orçamento temporal encerrado; reprocessar posteriormente.",
                status="interrompido",
            )
        await asyncio.sleep(max(0, seconds))

    @staticmethod
    def validate_url(url):
        parsed = urlsplit(url)
        if (
            parsed.scheme != "https"
            or parsed.netloc != "dadosabertos.camara.leg.br"
            or not parsed.path.startswith("/api/v2/")
            or parsed.fragment
        ):
            raise CollectionError("destino_invalido", "Destino fora da API autorizada.")

    async def request(self, url):
        self.validate_url(url)
        cooldown = self.store.cooldown(url)
        if cooldown:
            headers, received_at = cooldown
            until = retry_at((headers or {}).get("retry-after"), received_at)
            if until:
                await self.wait(max(0, (until - datetime.now(UTC)).total_seconds()))
        for attempt in range(self.max_attempts):
            await self.wait(
                max(0, self.last_started + self.interval - time.monotonic())
            )
            if self.requests >= self.max_requests:
                raise CollectionError(
                    "orcamento_requisicoes",
                    "Limite de requisições atingido.",
                    status="interrompido",
                )
            self.store.assert_owner()
            identifier = self.store.request_start(url)
            self.requests += 1
            self.last_started = time.monotonic()
            response = None
            try:
                remaining = min(self.request_seconds, self.deadline - time.monotonic())
                async with asyncio.timeout(remaining):
                    response = await self.client.get(url)
                body = response.content.decode(
                    response.encoding or "utf-8", errors="strict"
                )
                self.store.request_end(
                    identifier,
                    status="respondida",
                    status_http=response.status_code,
                    cabecalhos_resposta={
                        k: v for k, v in response.headers.items() if k in HEADERS
                    },
                    corpo_resposta=body,
                )
            except (
                httpx.TransportError,
                TimeoutError,
                UnicodeError,
                LookupError,
            ) as error:
                self.store.request_end(
                    identifier,
                    status="falha",
                    status_http=response.status_code if response else None,
                    erro_tipo=type(error).__name__,
                    erro_mensagem="Falha de comunicação ou decodificação da resposta.",
                )
                if isinstance(error, (UnicodeError, LookupError)):
                    raise CollectionError(
                        "decodificacao_invalida",
                        "Não foi possível preservar o texto da fonte.",
                    ) from error
                if attempt + 1 == self.max_attempts:
                    raise CollectionError(
                        "comunicacao_esgotada",
                        "Tentativas de comunicação esgotadas.",
                        status="falha",
                    ) from error
                await self.wait(min(60, 2 ** (attempt + 1)) + random.random())
                continue
            if response.status_code in RETRYABLE:
                value = response.headers.get("retry-after")
                until = retry_at(value, datetime.now(UTC))
                if value and until is None:
                    self.store.occurrence(
                        "retry_after_invalido",
                        "Cabeçalho Retry-After inválido; usar espera local.",
                        request_id=identifier,
                        stage="comunicacao",
                    )
                if attempt + 1 == self.max_attempts:
                    raise CollectionError(
                        "http_esgotado",
                        f"HTTP {response.status_code}: tentativas esgotadas.",
                        status="falha",
                        details={
                            "requisicao_id": identifier,
                            "tentar_apos": until.isoformat() if until else None,
                        },
                    )
                delay = min(60, 2 ** (attempt + 1)) + random.random()
                if until:
                    delay = max(delay, (until - datetime.now(UTC)).total_seconds())
                await self.wait(delay)
                continue
            if response.status_code != 200:
                raise CollectionError(
                    "http_nao_recuperavel",
                    f"HTTP {response.status_code}; resposta não aplicada.",
                    status="falha",
                    details={"requisicao_id": identifier},
                )
            try:
                payload = json.loads(
                    body,
                    object_pairs_hook=no_duplicate_properties,
                    parse_constant=reject_constant,
                )
            except (ValueError, CollectionError) as error:
                raise CollectionError(
                    "json_invalido",
                    "Resposta não é um JSON válido e inequívoco.",
                    details={"requisicao_id": identifier},
                ) from error
            self.store.request_ids.append(identifier)
            return object_value(payload, "resposta")
        raise AssertionError("Número de tentativas inválido.")

    async def fetch(self, path, *, many=False, paginated=False):
        url = API_ROOT + path
        if paginated:
            url += "?" + urlencode(
                {"itens": 100, "pagina": 1, "ordenarPor": "id", "ordem": "ASC"}
            )
        initial = urlsplit(url)
        filters = {
            k: v
            for k, v in parse_qs(initial.query).items()
            if k not in {"pagina", "itens"}
        }
        visited = set()
        page_bodies = set()
        rows = []
        while True:
            if url in visited:
                raise CollectionError(
                    "paginacao_ciclica", "Link de paginação repetido."
                )
            visited.add(url)
            payload = await self.request(url)
            if "dados" not in payload:
                raise CollectionError("dados_ausentes", "Resposta não contém dados.")
            data = (
                list_value(payload["dados"], path)
                if many
                else object_value(payload["dados"], path)
            )
            self.store.received += len(data) if many else 1
            links = payload.get("links")
            if not isinstance(links, list) or any(
                not isinstance(link, dict) for link in links
            ):
                raise CollectionError(
                    "links_invalidos", "Resposta sem estrutura de links verificável."
                )
            next_links = [
                link.get("href") for link in links if link.get("rel") == "next"
            ]
            if len(next_links) > 1 or (next_links and not many):
                raise CollectionError(
                    "paginacao_invalida", "Paginação incompatível com o recurso."
                )
            if not many:
                return data
            digest = canonical(data)
            if data and digest in page_bodies:
                raise CollectionError(
                    "pagina_sem_avanco", "Página repetida; conjunto não aplicado."
                )
            page_bodies.add(digest)
            rows.extend(data)
            if not next_links:
                # Adaptadores abaixo usam endpoints conhecidos sem paginação ou
                # listagens que fornecem links. Nunca usar somente len(data).
                return rows
            if not data or not isinstance(next_links[0], str):
                raise CollectionError(
                    "paginacao_invalida", "Próxima página sem progresso."
                )
            next_url = urljoin(url, next_links[0])
            self.validate_url(next_url)
            parsed = urlsplit(next_url)
            next_filters = {
                k: v
                for k, v in parse_qs(parsed.query).items()
                if k not in {"pagina", "itens"}
            }
            if parsed.path != initial.path or next_filters != filters:
                raise CollectionError(
                    "filtro_alterado", "Próxima página altera o recurso ou os filtros."
                )
            url = next_url
