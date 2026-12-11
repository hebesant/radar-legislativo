"""Execução sequencial da amostra e da coleta histórica."""

import asyncio
import hashlib
import json
import logging
import math
from contextlib import suppress
from dataclasses import asdict, dataclass, replace
from pathlib import Path

import httpx
import sqlalchemy as sa

from radar_data import schema as s
from radar_data.camara import CamaraClient
from radar_data.collection_store import CollectionStore
from radar_data.historical import PROFILE, HistoricalScope
from radar_data.identity import CollectionError
from radar_data.sample_data import SampleData

LOG = logging.getLogger(__name__)


@dataclass(frozen=True)
class SampleConfig:
    propositions: tuple[int, ...] = (535373, 2344938)
    votings: tuple[str, ...] = ("2344938-60",)
    legislatures: tuple[int, ...] = (55, 56, 57)
    interval: float = 1.0
    max_requests: int = 5000
    max_seconds: float = 7200
    heartbeat_seconds: float = 15
    max_targets: int = 10000

    def __post_init__(self):
        if (
            not all(
                math.isfinite(v)
                for v in [self.interval, self.max_seconds, self.heartbeat_seconds]
            )
            or self.interval < 0
            or self.max_requests < 1
            or self.max_seconds <= 0
            or self.heartbeat_seconds <= 0
            or self.max_targets < 1
        ):
            raise ValueError(
                "Limites da coleta devem ser positivos; intervalo pode ser zero nos testes."
            )


def collector_version(profile="amostra-v1"):
    root = Path(__file__).resolve().parent
    digest = hashlib.sha256()
    for path in sorted(root.glob("*.py")):
        digest.update(path.name.encode())
        digest.update(path.read_bytes())
    lock = root.parent / "uv.lock"
    if lock.exists():
        digest.update(lock.read_bytes())
    return f"{profile}:sha256:" + digest.hexdigest()


async def heartbeat(engine, store, interval):
    while True:
        await asyncio.sleep(interval)
        # Não compartilhar a conexão proprietária com o heartbeat.
        with engine.begin() as connection:
            connection.execute(
                s.coleta_execucao.update()
                .where(
                    s.coleta_execucao.c.id == store.execution_id,
                    s.coleta_execucao.c.status == "em_execucao",
                )
                .values(heartbeat_em=sa.func.clock_timestamp())
            )
            if store.item_id:
                connection.execute(
                    s.coleta_item.update()
                    .where(
                        s.coleta_item.c.id == store.item_id,
                        s.coleta_item.c.status == "em_execucao",
                        s.coleta_item.c.worker_id == store.worker,
                    )
                    .values(heartbeat_em=sa.func.clock_timestamp())
                )


async def run_sample(engine, config=None, *, transport=None, origin=None):
    return await run_collection(
        engine, config or SampleConfig(), transport=transport, origin=origin,
    )


async def run_collection(engine, config, *, historical=None, transport=None, origin=None):
    profile = PROFILE if historical is not None else "amostra-v1"
    parameters = {
        "perfil": profile,
        "limite_expansao": "dependencias_diretas_e_cadastros",
    }
    known, targets = set(), set()
    with engine.connect() as connection:
        store = CollectionStore(connection)
        beating = None
        try:
            store.acquire()
            if origin is not None:
                with connection.begin():
                    old = connection.scalar(
                        sa.select(s.coleta_execucao.c.parametros).where(
                            s.coleta_execucao.c.id == origin
                        )
                    )
                if not old or old.get("perfil") != profile:
                    raise CollectionError(
                        "origem_invalida",
                        "Execução de origem não encontrada para este perfil de coleta.",
                    )
                old_config = old["escopo"]
                if historical is not None:
                    historical = HistoricalScope.from_parameters(old_config)
                else:
                    config = replace(
                        config,
                        propositions=tuple(old_config["propositions"]),
                        votings=tuple(old_config["votings"]),
                        legislatures=tuple(old_config["legislatures"]),
                    )
            with connection.begin():
                clock = sa.func.clock_timestamp()
                now, today = connection.execute(
                    sa.select(
                        clock, sa.cast(sa.func.timezone("America/Sao_Paulo", clock), sa.Date),
                    )
                ).one()
            if historical is not None:
                historical = historical.with_cutoff(today)
                parameters["escopo"] = historical.parameters()
                parameters["data_corte"] = historical.end.isoformat()
                parameters["limites"] = {
                    "requisicoes": config.max_requests,
                    "segundos": config.max_seconds,
                    "alvos": config.max_targets,
                    "intervalo_segundos": config.interval,
                }
                store.start_execution(
                    parameters, collector_version(profile), origin,
                    initial_tasks=historical.initial_tasks(),
                )
                plan = store.pending()
            else:
                parameters["escopo"] = asdict(config)
                parameters["data_corte"] = now.isoformat()
                store.start_execution(parameters, collector_version(), origin)
                tasks = [("legislatura", v) for v in config.legislatures]
                tasks += [("amostra_proposicao", v) for v in config.propositions]
                tasks += [("amostra_votacao", v) for v in config.votings]
                plan = store.plan(tasks, origin)
            LOG.info("execucao=%s perfil=%s iniciada", store.execution_id, profile)
            beating = asyncio.create_task(
                heartbeat(engine, store, config.heartbeat_seconds)
            )
            interrupted = False
            async with httpx.AsyncClient(
                transport=transport,
                timeout=httpx.Timeout(60, connect=10, write=10, pool=10),
                follow_redirects=False,
                headers={
                    "Accept": "application/json",
                    "User-Agent": "RadarLegislativo/0.1 (coletor-academico)",
                },
            ) as client:
                api = CamaraClient(
                    client,
                    store,
                    interval=config.interval,
                    max_requests=config.max_requests,
                    max_seconds=config.max_seconds,
                )
                processed = False
                for identifier, resource, target, params in plan:
                    processed = True
                    if beating.done():
                        beating.result()
                    store.start_item(identifier)
                    LOG.info(
                        "execucao=%s item=%s recurso=%s alvo=%s iniciado",
                        store.execution_id,
                        identifier,
                        resource,
                        target,
                    )
                    builder = SampleData(
                        api,
                        known=known,
                        targets=targets,
                        max_targets=config.max_targets,
                    )
                    try:
                        if historical is not None:
                            await historical.process(store, builder, resource, target, params)
                        elif resource == "legislatura":
                            await builder.legislature(target)
                        elif resource == "amostra_proposicao":
                            await builder.proposition_bundle(target)
                        else:
                            await builder.voting_bundle(target)
                        if beating.done():
                            beating.result()
                        await api.wait(0)
                        counts = store.publish(builder.bundle)
                        known.update(builder.bundle.resolved)
                        LOG.info(
                            "execucao=%s item=%s sucesso %s",
                            store.execution_id,
                            identifier,
                            json.dumps(counts),
                        )
                    except CollectionError as error:
                        store.fail(error)
                        LOG.warning(
                            "execucao=%s item=%s %s codigo=%s",
                            store.execution_id,
                            identifier,
                            error.status,
                            error.code,
                        )
                        if error.status == "interrompido":
                            interrupted = True
                            break
                    except (sa.exc.IntegrityError, sa.exc.DataError) as error:
                        store.fail(
                            CollectionError(
                                "restricao_banco",
                                "Dados recusados pelas restrições do esquema.",
                                details={"tipo": type(error).__name__},
                            )
                        )
                        LOG.warning(
                            "execucao=%s item=%s inconsistente codigo=restricao_banco",
                            store.execution_id,
                            identifier,
                        )
                if not processed:
                    store.occurrence(
                        "escopo_vazio_validado",
                        "Nenhum item pendente no recorte solicitado.",
                        level="informacao",
                    )
            return store.finish(interrupted=interrupted)
        finally:
            if beating:
                beating.cancel()
                with suppress(asyncio.CancelledError, Exception):
                    await beating
            store.release()
