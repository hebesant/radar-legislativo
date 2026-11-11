"""Auditoria persistente e publicação atômica de uma unidade da amostra."""

import uuid
from urllib.parse import parse_qs, urlsplit

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import insert

from radar_data import schema as s
from radar_data.identity import CollectionError, lock_key, task_key

SAMPLE_LOCK = lock_key("radar:amostra:v1:escrita")
KEYS = {
    "partido": ("id",),
    "parlamentar": ("id",),
    "legislatura": ("id",),
    "tema": ("cod",),
    "proposicao": ("id",),
    "votacao": ("id",),
    "parlamentar_legislatura": ("parlamentar_id", "legislatura_id"),
    "parlamentar_historico": ("parlamentar_id", "chave_coleta"),
    "proposicao_autor": ("proposicao_id", "ordem_assinatura"),
    "proposicao_tema": ("proposicao_id", "cod_tema"),
    "proposicao_tramitacao": ("proposicao_id", "sequencia"),
    "proposicao_relacionada": ("proposicao_id", "proposicao_relacionada_id"),
    "votacao_objeto": ("votacao_id", "proposicao_id"),
    "votacao_proposicao": ("votacao_id", "proposicao_id"),
    "voto": ("votacao_id", "chave_coleta"),
}
ORDER = tuple(KEYS)


class Bundle:
    def __init__(self):
        self.rows = {name: {} for name in KEYS}
        self.snapshots = []
        self.resolved = set()

    def add(self, name, row):
        key = tuple(row[k] for k in KEYS[name])
        previous = self.rows[name].get(key)
        if previous is not None and previous != row:
            raise CollectionError(
                "chave_conflitante",
                f"Conteúdos conflitantes em {name}.",
                details={"tabela": name, "chave": list(key)},
            )
        self.rows[name][key] = row

    def snapshot(self, name, scope, value):
        self.snapshots.append((name, scope, value))


class CollectionStore:
    """Uma conexão dedicada mantém o lock global da amostra até o encerramento.

    O lock conservador cobre todas as tabelas escritas pelo modo amostra, inclusive
    dependências compartilhadas. Não é um executor genérico de tarefas paralelas.
    """

    def __init__(self, connection):
        self.connection = connection
        self.worker = str(uuid.uuid4())
        self.execution_id = None
        self.item_id = None
        self.request_ids = []
        self.received = 0
        self.sequence = 0
        self.backend_pid = None
        self.owns_lock = False

    def acquire(self):
        with self.connection.begin():
            if not self.connection.scalar(
                sa.text("SELECT pg_try_advisory_lock(:key)"), {"key": SAMPLE_LOCK}
            ):
                raise CollectionError(
                    "amostra_ocupada",
                    "Já existe uma amostra em processamento.",
                    status="falha",
                )
            self.owns_lock = True
            self.backend_pid = self.connection.scalar(
                sa.text("SELECT pg_backend_pid()")
            )
            revision = self.connection.scalar(
                sa.select(sa.column("version_num")).select_from(
                    sa.table("radar_alembic_version")
                )
            )
            if revision != "0001":
                raise CollectionError(
                    "migration_incompativel",
                    "Aplique a migration 0001 antes da coleta.",
                    status="falha",
                )

    def assert_owner(self):
        if self.connection.closed or self.connection.invalidated:
            raise CollectionError(
                "sessao_perdida",
                "A sessão proprietária foi perdida.",
                status="interrompido",
            )

    def release(self):
        if (
            self.owns_lock
            and not self.connection.closed
            and not self.connection.invalidated
        ):
            try:
                self.connection.rollback()
                with self.connection.begin():
                    self.connection.execute(
                        sa.text("SELECT pg_advisory_unlock(:key)"), {"key": SAMPLE_LOCK}
                    )
            except sa.exc.DBAPIError:
                self.connection.invalidate()

    def start_execution(self, parameters, version, origin=None):
        self.assert_owner()
        with self.connection.begin():
            if origin is not None:
                old = (
                    self.connection.execute(
                        sa.select(s.coleta_execucao)
                        .where(s.coleta_execucao.c.id == origin)
                        .with_for_update()
                    )
                    .mappings()
                    .one_or_none()
                )
                if old is None or old["parametros"].get("perfil") != "amostra-v1":
                    raise CollectionError(
                        "origem_invalida", "Origem não é uma execução de amostra."
                    )
                if old["status"] == "em_execucao":
                    active = list(
                        self.connection.scalars(
                            sa.select(s.coleta_item.c.id).where(
                                s.coleta_item.c.execucao_id == origin,
                                s.coleta_item.c.status == "em_execucao",
                            )
                        )
                    )
                    if active:
                        self.connection.execute(
                            s.coleta_requisicao.update()
                            .where(
                                s.coleta_requisicao.c.item_id.in_(active),
                                s.coleta_requisicao.c.status == "em_execucao",
                            )
                            .values(
                                status="interrompida",
                                finalizado_em=sa.func.clock_timestamp(),
                            )
                        )
                        self.connection.execute(
                            s.coleta_item.update()
                            .where(s.coleta_item.c.id.in_(active))
                            .values(
                                status="interrompido",
                                finalizado_em=sa.func.clock_timestamp(),
                            )
                        )
                    self.connection.execute(
                        s.coleta_execucao.update()
                        .where(s.coleta_execucao.c.id == origin)
                        .values(
                            status="interrompida",
                            finalizado_em=sa.func.clock_timestamp(),
                        )
                    )
                    self.connection.execute(
                        s.coleta_ocorrencia.insert().values(
                            execucao_id=origin,
                            nivel="aviso",
                            etapa="gravacao",
                            codigo="execucao_orfa",
                            mensagem="Execução sem proprietário recuperada após aquisição do lock da amostra.",
                        )
                    )
            self.execution_id = self.connection.scalar(
                s.coleta_execucao.insert()
                .values(
                    tipo="reprocessamento" if origin else "carga_inicial",
                    parametros=parameters,
                    versao_coletor=version,
                    worker_id=self.worker,
                    heartbeat_em=sa.func.clock_timestamp(),
                    origem_execucao_id=origin,
                )
                .returning(s.coleta_execucao.c.id)
            )

    def plan(self, tasks, origin=None):
        result = []
        with self.connection.begin():
            for resource, target in tasks:
                params = {"perfil": "amostra-v1"}
                key = task_key(resource, str(target), params)
                old = None
                if origin:
                    old = (
                        self.connection.execute(
                            sa.select(s.coleta_item).where(
                                s.coleta_item.c.execucao_id == origin,
                                s.coleta_item.c.chave_tarefa == key,
                            )
                        )
                        .mappings()
                        .one_or_none()
                    )
                    if old and old["status"] == "sucesso":
                        continue
                item_id = self.connection.scalar(
                    s.coleta_item.insert()
                    .values(
                        execucao_id=self.execution_id,
                        recurso=resource,
                        chave_recurso=str(target),
                        parametros=params,
                        chave_tarefa=key,
                        origem_item_id=old["id"] if old else None,
                    )
                    .returning(s.coleta_item.c.id)
                )
                result.append((item_id, resource, target))
        return result

    def start_item(self, item_id):
        self.assert_owner()
        with self.connection.begin():
            row = (
                self.connection.execute(
                    sa.select(s.coleta_item)
                    .where(
                        s.coleta_item.c.id == item_id,
                        s.coleta_item.c.execucao_id == self.execution_id,
                        s.coleta_item.c.status == "pendente",
                    )
                    .with_for_update()
                )
                .mappings()
                .one()
            )
            if row["chave_tarefa"] != task_key(
                row["recurso"], row["chave_recurso"], row["parametros"]
            ):
                raise CollectionError(
                    "identidade_alterada", "Identidade imutável do item foi alterada."
                )
            self.connection.execute(
                s.coleta_item.update()
                .where(s.coleta_item.c.id == item_id)
                .values(
                    status="em_execucao",
                    worker_id=self.worker,
                    iniciado_em=sa.func.clock_timestamp(),
                    heartbeat_em=sa.func.clock_timestamp(),
                )
            )
        self.item_id = item_id
        self.request_ids = []
        self.received = 0
        self.sequence = 0

    def request_start(self, url):
        self.assert_owner()
        self.sequence += 1
        with self.connection.begin():
            return self.connection.scalar(
                s.coleta_requisicao.insert()
                .values(
                    item_id=self.item_id,
                    numero_tentativa=self.sequence,
                    url=url,
                    parametros=parse_qs(urlsplit(url).query),
                )
                .returning(s.coleta_requisicao.c.id)
            )

    def request_end(self, identifier, **values):
        self.assert_owner()
        with self.connection.begin():
            self.connection.execute(
                s.coleta_requisicao.update()
                .where(
                    s.coleta_requisicao.c.id == identifier,
                    s.coleta_requisicao.c.item_id == self.item_id,
                )
                .values(finalizado_em=sa.func.clock_timestamp(), **values)
            )

    def occurrence(
        self,
        code,
        message,
        *,
        level="aviso",
        stage="validacao",
        details=None,
        request_id=None,
    ):
        self.assert_owner()
        with self.connection.begin():
            if request_id is not None:
                owner = self.connection.scalar(
                    sa.select(s.coleta_requisicao.c.item_id).where(
                        s.coleta_requisicao.c.id == request_id
                    )
                )
                if owner != self.item_id:
                    raise CollectionError(
                        "ocorrencia_invalida", "A requisição pertence a outro item."
                    )
            self.connection.execute(
                s.coleta_ocorrencia.insert().values(
                    execucao_id=self.execution_id,
                    item_id=self.item_id,
                    requisicao_id=request_id,
                    nivel=level,
                    etapa=stage,
                    codigo=code,
                    mensagem=message,
                    detalhes=details or {},
                )
            )

    def cooldown(self, url):
        with self.connection.begin():
            return self.connection.execute(
                sa.select(
                    s.coleta_requisicao.c.cabecalhos_resposta,
                    s.coleta_requisicao.c.finalizado_em,
                )
                .where(
                    s.coleta_requisicao.c.url == url,
                    s.coleta_requisicao.c.status_http.in_([429, 503]),
                )
                .order_by(s.coleta_requisicao.c.id.desc())
                .limit(1)
            ).first()

    def publish(self, bundle):
        self.assert_owner()
        counts = {
            "registros_inseridos": 0,
            "registros_atualizados": 0,
            "registros_desativados": 0,
        }
        with self.connection.begin():
            # Confirma a mesma sessão; não continuar após reconexão silenciosa.
            if (
                self.connection.scalar(sa.text("SELECT pg_backend_pid()"))
                != self.backend_pid
            ):
                raise CollectionError(
                    "sessao_perdida",
                    "Publicação recusada em outra sessão.",
                    status="interrompido",
                )
            for name, scope, value in bundle.snapshots:
                table = getattr(s, name)
                current = (
                    self.connection.execute(
                        sa.select(table).where(table.c[scope] == value)
                    )
                    .mappings()
                    .all()
                )
                wanted = {
                    key for key, row in bundle.rows[name].items() if row[scope] == value
                }
                absent = [
                    row
                    for row in current
                    if tuple(row[k] for k in KEYS[name]) not in wanted
                ]
                if absent and not wanted:
                    raise CollectionError(
                        "conjunto_esvaziado",
                        f"{name} ficou vazio após uma coleta não vazia; revisar antes de reconciliar.",
                    )
                if absent and "ativo" not in table.c:
                    raise CollectionError(
                        "associacao_removida",
                        f"Remoção em {name} exige revisão; exclusão física não está habilitada.",
                    )
                if absent:
                    identifiers = [row["id"] for row in absent if row["ativo"]]
                    if identifiers:
                        self.connection.execute(
                            table.update()
                            .where(table.c.id.in_(identifiers))
                            .values(ativo=False)
                        )
                        counts["registros_desativados"] += len(identifiers)
            for name in ORDER:
                table = getattr(s, name)
                for row in bundle.rows[name].values():
                    keys = KEYS[name]
                    if name == "voto" and row.get("parlamentar_id") is not None:
                        keys = ("votacao_id", "parlamentar_id")
                    where = sa.and_(*(table.c[k] == row[k] for k in keys))
                    previous = (
                        self.connection.execute(sa.select(table).where(where))
                        .mappings()
                        .one_or_none()
                    )
                    if previous and all(previous[k] == v for k, v in row.items()):
                        continue
                    statement = insert(table).values(**row)
                    updates = {k: statement.excluded[k] for k in row if k not in keys}
                    if updates:
                        statement = statement.on_conflict_do_update(
                            index_elements=list(keys), set_=updates
                        )
                    else:
                        statement = statement.on_conflict_do_nothing(
                            index_elements=list(keys)
                        )
                    self.connection.execute(statement)
                    counts[
                        "registros_atualizados" if previous else "registros_inseridos"
                    ] += 1
            if self.request_ids:
                self.connection.execute(
                    s.coleta_requisicao.update()
                    .where(
                        s.coleta_requisicao.c.id.in_(self.request_ids),
                        s.coleta_requisicao.c.item_id == self.item_id,
                    )
                    .values(utilizada_na_gravacao=True)
                )
            self.connection.execute(
                s.coleta_item.update()
                .where(
                    s.coleta_item.c.id == self.item_id,
                    s.coleta_item.c.worker_id == self.worker,
                )
                .values(
                    status="sucesso",
                    finalizado_em=sa.func.clock_timestamp(),
                    registros_recebidos=self.received,
                    **counts,
                )
            )
        return counts

    def fail(self, error):
        self.connection.rollback()
        self.occurrence(error.code, str(error), level="erro", details=error.details)
        with self.connection.begin():
            self.connection.execute(
                s.coleta_requisicao.update()
                .where(
                    s.coleta_requisicao.c.item_id == self.item_id,
                    s.coleta_requisicao.c.status == "em_execucao",
                )
                .values(status="interrompida", finalizado_em=sa.func.clock_timestamp())
            )
            self.connection.execute(
                s.coleta_item.update()
                .where(s.coleta_item.c.id == self.item_id)
                .values(
                    status=error.status,
                    finalizado_em=sa.func.clock_timestamp(),
                    registros_recebidos=None,
                )
            )

    def finish(self, *, interrupted=False):
        with self.connection.begin():
            statuses = list(
                self.connection.scalars(
                    sa.select(s.coleta_item.c.status).where(
                        s.coleta_item.c.execucao_id == self.execution_id
                    )
                )
            )
            status = (
                "interrompida"
                if interrupted
                else (
                    "sucesso"
                    if all(v == "sucesso" for v in statuses)
                    else ("parcial" if "sucesso" in statuses else "falha")
                )
            )
            self.connection.execute(
                s.coleta_execucao.update()
                .where(s.coleta_execucao.c.id == self.execution_id)
                .values(
                    status=status,
                    descoberta_concluida=status == "sucesso",
                    finalizado_em=sa.func.clock_timestamp(),
                )
            )
        return {
            "execucao_id": self.execution_id,
            "status": status,
            "itens": len(statuses),
            "sucessos": statuses.count("sucesso"),
        }
