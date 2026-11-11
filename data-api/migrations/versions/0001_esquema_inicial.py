"""cria esquema legislativo e controle da coleta

Revision ID: 0001
Revises:
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "coleta_execucao",
        sa.Column(
            "id",
            sa.BigInteger(),
            sa.Identity(always=False),
            autoincrement=True,
            nullable=False,
            comment="Identificador local da rodada do coletor.",
        ),
        sa.Column(
            "tipo",
            sa.String(length=32),
            nullable=False,
            comment="Finalidade da rodada. Os valores não representam recursos nem endpoints.",
        ),
        sa.Column(
            "parametros",
            postgresql.JSONB(none_as_null=True, astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
            comment="Recorte solicitado, filtros e configuração relevante da rodada, preservados como objeto JSON. Não registrar credenciais ou segredos.",
        ),
        sa.Column(
            "status",
            sa.String(length=32),
            server_default=sa.text("'em_execucao'"),
            nullable=False,
            comment="Estado da rodada: em_execucao enquanto houver descoberta ou trabalho; sucesso somente com descoberta_concluida=true e todos os itens bem-sucedidos; parcial quando existe sucesso confirmado junto de falha, inconsistência ou escopo não concluído; falha quando encerrada sem sucesso útil por problema não recuperado; interrompida para parada antes da conclusão, inclusive recuperação confirmada de coordenador perdido. Priorizar interrupção quando esse é o motivo do encerramento. Não finalizar enquanto houver item com proprietário ativo nem alterar execução terminal para simular retomada. Reprocessamentos geram nova execução; a revisão do resultado terminal anterior exige ocorrência explícita, sem reabrir trabalho.",
        ),
        sa.Column(
            "iniciado_em",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
            comment="Instante conhecido de início da rodada. Usar conexão e serialização em UTC; não é uma data de evento legislativo.",
        ),
        sa.Column(
            "finalizado_em",
            sa.DateTime(timezone=True),
            nullable=True,
            comment="Instante conhecido de encerramento em UTC. Nulo enquanto a rodada não foi encerrada; interrupção deve ser registrada explicitamente quando identificada.",
        ),
        sa.Column(
            "versao_coletor",
            sa.Text(),
            nullable=False,
            comment="Identificação da versão efetivamente executada, como commit ou versão de build. Registrar alterações locais quando houver; não inventar uma versão estável para código não identificado.",
        ),
        sa.Column(
            "origem_execucao_id",
            sa.BigInteger(),
            nullable=True,
            comment="Execução anterior que motivou esta rodada de reprocessamento; opcional. Criar uma nova execução sem reabrir ou apagar a anterior. Origem deve ser anterior e o encadeamento acíclico, validados transacionalmente; a FK e o CHECK local só impedem origem inexistente e autorreferência direta.",
        ),
        sa.Column(
            "descoberta_concluida",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
            comment="true somente após descobrir e persistir todo o escopo de trabalho previsto. Sucesso exige este marcador e todos os itens concluídos com sucesso. Resultado sem itens só é sucesso quando o escopo completo vazio foi validado e registrado. Não concluir execução apenas porque terminaram os itens já conhecidos.",
        ),
        sa.Column(
            "worker_id",
            sa.Text(),
            nullable=True,
            comment="Identificador único da instância do coordenador, diferente a cada início de processo. Diagnóstico, não prova de propriedade. O coordenador deve manter advisory lock de sessão para o ID desta execução em conexão dedicada; perda da conexão exige parar e não reconectar para continuar silenciosamente.",
        ),
        sa.Column(
            "heartbeat_em",
            sa.DateTime(timezone=True),
            nullable=True,
            comment="Último sinal conhecido de atividade do coordenador, em UTC usando relógio do banco. Atraso serve apenas para localizar suspeitas; confirmar ausência de proprietário pelo advisory lock e verificar itens ainda ativos antes de encerrar uma execução como interrompida. Não é prazo de concessão nem autoriza tomar trabalho vivo.",
        ),
        sa.CheckConstraint(
            "jsonb_typeof(parametros) = 'object'", name="ck_coleta_execucao_parametros"
        ),
        sa.CheckConstraint(
            "status <> 'sucesso' OR descoberta_concluida",
            name="ck_coleta_execucao_descoberta_concluida",
        ),
        sa.CheckConstraint(
            "status IN ('em_execucao', 'sucesso', 'parcial', 'falha', 'interrompida')",
            name="ck_coleta_execucao_status",
        ),
        sa.CheckConstraint(
            "tipo IN ('carga_inicial', 'atualizacao', 'reprocessamento')",
            name="ck_coleta_execucao_tipo",
        ),
        sa.CheckConstraint(
            "versao_coletor ~ '[^[:space:]]'", name="ck_coleta_execucao_versao_coletor"
        ),
        sa.CheckConstraint(
            "worker_id IS NULL OR worker_id ~ '[^[:space:]]'",
            name="ck_coleta_execucao_worker_id",
        ),
        sa.CheckConstraint(
            "finalizado_em IS NULL OR finalizado_em >= iniciado_em",
            name="ck_coleta_execucao_finalizado_em",
        ),
        sa.CheckConstraint(
            "heartbeat_em IS NULL OR heartbeat_em >= iniciado_em",
            name="ck_coleta_execucao_heartbeat_em",
        ),
        sa.CheckConstraint(
            "origem_execucao_id IS NULL OR origem_execucao_id <> id",
            name="ck_coleta_execucao_origem_execucao_id",
        ),
        sa.ForeignKeyConstraint(
            ["origem_execucao_id"],
            ["coleta_execucao.id"],
            name="fk_coleta_execucao_origem_execucao_id",
            onupdate="NO ACTION",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_coleta_execucao")),
        comment="Rodada do coletor, com coordenação exclusiva por advisory lock de sessão e escopo descoberto explicitamente. Itens independentes confirmam seus próprios dados. Retomada cria nova execução ligada por origem_execucao_id, preservando status e auditoria anteriores. Heartbeat é diagnóstico; relógio ou atraso isolado não autoriza assumir propriedade. Encerramento requer conclusão ou interrupção verificada da coordenação e dos itens. Protocolo de bloqueios, transações e recuperação está documentado no subitem 5.3 e precisa ser implementado no coletor.",
    )
    op.create_index(
        "ix_coleta_execucao_iniciado_em",
        "coleta_execucao",
        ["iniciado_em"],
        unique=False,
    )
    op.create_index(
        "ix_coleta_execucao_origem",
        "coleta_execucao",
        ["origem_execucao_id"],
        unique=False,
    )
    op.create_index(
        "ix_coleta_execucao_status_heartbeat",
        "coleta_execucao",
        ["status", "heartbeat_em"],
        unique=False,
    )
    op.create_table(
        "legislatura",
        sa.Column(
            "id",
            sa.Integer(),
            autoincrement=False,
            nullable=False,
            comment="ID da legislatura na API da Câmara.",
        ),
        sa.Column(
            "data_inicio", sa.Date(), nullable=False, comment="Campo dataInicio da API."
        ),
        sa.Column(
            "data_fim", sa.Date(), nullable=False, comment="Campo dataFim da API."
        ),
        sa.CheckConstraint("data_fim >= data_inicio", name="ck_legislatura_data_fim"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_legislatura")),
        comment="Período de cada legislatura. Fonte: /legislaturas e /legislaturas/{id}.",
    )
    op.create_table(
        "parlamentar",
        sa.Column(
            "id",
            sa.Integer(),
            autoincrement=False,
            nullable=False,
            comment="ID do deputado na API da Câmara, preservado entre legislaturas.",
        ),
        sa.Column(
            "url_foto",
            sa.Text(),
            nullable=True,
            comment="Valor mais recente disponível na coleta; pode ser nulo na fonte.",
        ),
        sa.Column(
            "nome",
            sa.String(length=255),
            nullable=True,
            comment="Nome parlamentar mais recente disponível na fonte. Pode ser nulo em listagens históricas; tentar complementar pelo detalhe do deputado sem inventar valor ou identificar pessoas por nome. Não substituir nomes históricos pelo nome atual.",
        ),
        sa.Column(
            "nome_civil",
            sa.String(length=255),
            nullable=True,
            comment="Nome completo no registro civil.",
        ),
        sa.Column(
            "email",
            sa.String(length=255),
            nullable=True,
            comment="Valor mais recente disponível na coleta; pode ser nulo na fonte.",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_parlamentar")),
        comment="Identidade do deputado pelo ID da Câmara. Nome parlamentar, foto e e-mail representam os valores mais recentes coletados; o histórico preserva os valores recebidos em cada evento.",
    )
    op.create_table(
        "partido",
        sa.Column("id", sa.Integer(), autoincrement=False, nullable=False),
        sa.Column("url_logo", sa.Text(), nullable=True),
        sa.Column("sigla", sa.String(length=255), nullable=False),
        sa.Column("nome", sa.String(length=255), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_partido")),
        comment="Cadastro por ID da Câmara. Sigla e nome do cadastro não substituem os valores históricos recebidos em parlamentar_historico.",
    )
    op.create_table(
        "proposicao",
        sa.Column("id", sa.Integer(), autoincrement=False, nullable=False),
        sa.Column("sigla_tipo", sa.Text(), nullable=False),
        sa.Column(
            "cod_tipo",
            sa.Integer(),
            nullable=True,
            comment="codTipo da API, preservado além da sigla. Opcional para não presumir cobertura integral dos registros históricos; validar na coleta.",
        ),
        sa.Column(
            "descricao_tipo",
            sa.Text(),
            nullable=True,
            comment="descricaoTipo da API. Descrição opcional do tipo da proposição.",
        ),
        sa.Column("numero", sa.Integer(), nullable=False),
        sa.Column(
            "ano",
            sa.Integer(),
            nullable=False,
            comment="ano informado pela API. Preservar o valor 0 recebido em proposições acessórias; não inferir o ano pela data de apresentação nem exibir 0 como ano convencional.",
        ),
        sa.Column("ementa", sa.Text(), nullable=False),
        sa.Column(
            "ementa_detalhada",
            sa.Text(),
            nullable=True,
            comment="ementaDetalhada da API. Informação complementar à ementa; pode ser nula ou vazia.",
        ),
        sa.Column(
            "keywords",
            sa.Text(),
            nullable=True,
            comment="Texto original de keywords da API; pode ser nulo. Preservar sem depender de separação por vírgulas.",
        ),
        sa.Column(
            "data_apresentacao",
            sa.DateTime(timezone=True),
            nullable=True,
            comment="Instante de dataApresentacao normalizado para UTC. Preencher somente com offset explícito válido da fonte ou fuso de origem confirmado e documentado para este campo e período. Sem confirmação, manter SQL NULL e preservar data_apresentacao_original. Não assumir UTC, horário de Brasília ou deslocamento fixo para valores sem offset. Quando aplicável, usar as regras históricas da região IANA confirmada; horários ambíguos ou inexistentes sem resolução também permanecem nulos. Configurar conexão e serialização em UTC; TIMESTAMPTZ preserva o instante, não o nome do fuso original. Não usar o horário de coleta como substituto.",
        ),
        sa.Column(
            "data_apresentacao_original",
            sa.Text(),
            nullable=False,
            comment="Valor textual original de dataApresentacao da API, preservado exatamente como recebido, inclusive precisão e eventual offset. Não acrescentar Z, offset, horário ou fuso. Ausência na fonte permanece SQL NULL quando permitida; não substituir pelo horário de coleta. O campo data_apresentacao guarda somente o instante convertido quando o fuso é confirmado.",
        ),
        sa.Column("url_inteiro_teor", sa.Text(), nullable=True),
        sa.Column(
            "cod_situacao",
            sa.Integer(),
            nullable=True,
            comment="statusProposicao.codSituacao da API. Pode ser nulo, inclusive em proposições acessórias; não substituir ausência por código inventado.",
        ),
        sa.Column("descricao_situacao", sa.Text(), nullable=True),
        sa.Column(
            "uri_prop_principal",
            sa.Text(),
            nullable=True,
            comment="uriPropPrincipal original de /proposicoes/{id}. Campo opcional; preservar a URI recebida sem inferir vínculos quando nulo. Não substitui /relacionadas nem comprova, por si só, apensação, substituição ou histórico completo da relação.",
        ),
        sa.Column(
            "uri_prop_anterior",
            sa.Text(),
            nullable=True,
            comment="uriPropAnterior original de /proposicoes/{id}. Campo opcional; preservar a URI recebida sem inferir vínculos quando nulo. Não substitui /relacionadas nem comprova, por si só, apensação, substituição ou histórico completo da relação.",
        ),
        sa.Column(
            "uri_prop_posterior",
            sa.Text(),
            nullable=True,
            comment="uriPropPosterior original de /proposicoes/{id}. Campo opcional; preservar a URI recebida sem inferir vínculos quando nulo. Não substitui /relacionadas nem comprova, por si só, apensação, substituição ou histórico completo da relação.",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_proposicao")),
    )
    op.create_table(
        "tema",
        sa.Column("cod", sa.Integer(), autoincrement=False, nullable=False),
        sa.Column("nome", sa.Text(), nullable=True),
        sa.PrimaryKeyConstraint("cod", name=op.f("pk_tema")),
    )
    op.create_table(
        "votacao",
        sa.Column(
            "id",
            sa.String(length=255),
            autoincrement=False,
            nullable=False,
            comment='ID alfanumérico, ex: "2344938-60"',
        ),
        sa.Column("data", sa.Date(), nullable=False),
        sa.Column(
            "data_hora_registro",
            sa.DateTime(timezone=True),
            nullable=True,
            comment="Instante de dataHoraRegistro normalizado para UTC. Preencher somente com offset explícito válido da fonte ou fuso de origem confirmado e documentado para este campo e período. Sem confirmação, manter SQL NULL e preservar data_hora_registro_original. Não assumir UTC, horário de Brasília ou deslocamento fixo para valores sem offset. Quando aplicável, usar as regras históricas da região IANA confirmada; horários ambíguos ou inexistentes sem resolução também permanecem nulos. Configurar conexão e serialização em UTC; TIMESTAMPTZ preserva o instante, não o nome do fuso original. Não usar o horário de coleta como substituto. Momento de registro no sistema, distinto da data de ocorrência; não preencher usando votacao.data.",
        ),
        sa.Column(
            "data_hora_registro_original",
            sa.Text(),
            nullable=True,
            comment="Valor textual original de dataHoraRegistro da API, preservado exatamente como recebido, inclusive precisão e eventual offset. Não acrescentar Z, offset, horário ou fuso. Ausência na fonte permanece SQL NULL quando permitida; não substituir pelo horário de coleta. O campo data_hora_registro guarda somente o instante convertido quando o fuso é confirmado. Momento de registro no sistema, distinto de votacao.data.",
        ),
        sa.Column("sigla_orgao", sa.String(length=255), nullable=False),
        sa.Column("descricao", sa.Text(), nullable=True),
        sa.Column("aprovacao", sa.Boolean(), nullable=True),
        sa.Column(
            "efeitos_registrados",
            postgresql.JSONB(none_as_null=True, astext_type=sa.Text()),
            nullable=True,
            comment="Lista original de efeitosRegistrados de /votacoes/{id}, preservada como JSONB. SQL NULL indica informação ainda não coletada; [] indica consulta realizada com lista vazia; lista preenchida preserva os objetos recebidos. Não usar JSON null como substituto de SQL NULL nem aplicar valor padrão []. Não interpretar lista vazia como ausência de efeitos legislativos. Complementa, sem substituir, as proposições afetadas em votacao_proposicao. A fonte não define ID próprio por efeito; estrutura validada na OpenAPI, ainda sem amostra preenchida nas consultas realizadas.",
        ),
        sa.CheckConstraint(
            "jsonb_typeof(efeitos_registrados) = 'array'",
            name="ck_votacao_efeitos_registrados",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_votacao")),
        comment="Registro da votação. Os possíveis objetos são associados por votacao_objeto; as proposições afetadas, por votacao_proposicao. Não selecionar automaticamente um objeto confirmado a partir da lista de candidatos.",
    )
    op.create_table(
        "coleta_item",
        sa.Column(
            "id",
            sa.BigInteger(),
            sa.Identity(always=False),
            autoincrement=True,
            nullable=False,
            comment="Identificador local da unidade de trabalho.",
        ),
        sa.Column(
            "execucao_id",
            sa.BigInteger(),
            nullable=False,
            comment="Rodada do coletor à qual o item pertence.",
        ),
        sa.Column(
            "recurso",
            sa.Text(),
            nullable=False,
            comment="Nome estável do conjunto processado, como parlamentar_historico, proposicao_tramitacao ou voto. Convenção completa de nomes a definir no ponto 6.",
        ),
        sa.Column(
            "chave_recurso",
            sa.Text(),
            nullable=False,
            comment="Identificação estável do alvo do recurso, como ID do deputado, proposição ou votação. Não é URL de página nem chave_coleta legislativa. O par recurso/chave_recurso define o conjunto de exclusão concorrente, ignorando filtros para serializar tarefas que alterem o mesmo conjunto; chave_tarefa inclui os filtros e define identidade lógica. Recursos diferentes que escrevam conjuntos sobrepostos devem compartilhar um escopo de bloqueio documentado no ponto 6.",
        ),
        sa.Column(
            "parametros",
            postgresql.JSONB(none_as_null=True, astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
            comment="Objeto imutável com filtros lógicos efetivos e todo o escopo relevante à tarefa. Resolver parâmetros herdados da execução antes de gerar chave_tarefa. Paginação, tamanho de página, cursor e novas tentativas pertencem às requisições. Alteração de filtro após criar o item exige nova tarefa; não modificar sua identidade em andamento.",
        ),
        sa.Column(
            "status",
            sa.String(length=32),
            server_default=sa.text("'pendente'"),
            nullable=False,
            comment="Fluxo normal: pendente -> em_execucao -> sucesso, falha, inconsistente ou interrompido. HTTP 200 não implica sucesso. Reservar sob bloqueio de linha e advisory lock do conjunto; confirmar dados, respostas selecionadas, contadores e sucesso atomicamente. Estados terminais não são reabertos: falha, inconsistência ou interrupção podem originar novo item em nova execução de reprocessamento. Pendentes em execução interrompida não serão assumidos; podem ser copiados para a nova execução sem inventar início anterior.",
        ),
        sa.Column(
            "iniciado_em",
            sa.DateTime(timezone=True),
            nullable=True,
            comment="Instante conhecido de início em UTC. Nulo enquanto o item permanece pendente.",
        ),
        sa.Column(
            "finalizado_em",
            sa.DateTime(timezone=True),
            nullable=True,
            comment="Instante conhecido de encerramento em UTC. Nulo antes de encerrar o processamento; não atribuir data de evento da Câmara.",
        ),
        sa.Column(
            "registros_recebidos",
            sa.BigInteger(),
            nullable=True,
            comment="Quantidade de registros na resposta completa do recurso, somadas suas páginas sem contar novamente novas tentativas HTTP. Nulo quando a resposta completa não foi obtida e contada; zero somente quando houve resposta completa vazia. Contagem de respostas parciais e tentativas ficará na rastreabilidade do subitem 5.2.",
        ),
        sa.Column(
            "registros_inseridos",
            sa.BigInteger(),
            server_default=sa.text("0"),
            nullable=False,
            comment="Quantidade de registros inseridos e confirmados na gravação deste item. Não contar operações revertidas ou tentativas repetidas; critérios detalhados, inclusive reativação, serão definidos na implementação.",
        ),
        sa.Column(
            "registros_atualizados",
            sa.BigInteger(),
            server_default=sa.text("0"),
            nullable=False,
            comment="Quantidade de registros efetivamente atualizados e confirmados na gravação deste item. Não contar operações revertidas ou tentativas repetidas; critérios detalhados, inclusive reativação, serão definidos na implementação.",
        ),
        sa.Column(
            "registros_desativados",
            sa.BigInteger(),
            server_default=sa.text("0"),
            nullable=False,
            comment="Quantidade de registros desativados e confirmados na gravação deste item. Não contar operações revertidas ou tentativas repetidas; critérios detalhados, inclusive reativação, serão definidos na implementação.",
        ),
        sa.Column(
            "chave_tarefa",
            sa.String(length=67),
            nullable=False,
            comment="Identidade lógica versionada: v1: seguido de SHA-256 hexadecimal dos bytes UTF-8 do JSON canônico {recurso, chave_recurso, parametros}. Canonicalização v1: json.dumps com sort_keys=True, separators=(vírgula,dois-pontos), ensure_ascii=False e allow_nan=False. Usar parâmetros lógicos imutáveis, sem página, tamanho de página, cursor de transporte ou metadados de tentativa. Preservar ordem de arrays, tipos numéricos e valores; não normalizar filtros por inferência. Em conflito de hash, comparar os componentes e rejeitar colisão divergente. Não é chave de bloqueio global nem chave_coleta legislativa.",
        ),
        sa.Column(
            "origem_item_id",
            sa.BigInteger(),
            nullable=True,
            comment="Item anterior que motivou este reprocessamento, em outra execução ligada por origem_execucao_id. Validar mesma identidade lógica, origem anterior e cadeia acíclica; FKs simples não garantem essas condições. Nunca zerar tentativas nem reabrir item terminal. Para filtros alterados, criar tarefa diferente e registrar a relação apenas como contexto em ocorrência.",
        ),
        sa.Column(
            "worker_id",
            sa.Text(),
            nullable=True,
            comment="Identificador único da instância que assumiu o item, registrado ao passar de pendente para em_execucao. Metadado diagnóstico; propriedade efetiva depende de bloqueio de linha na reserva e advisory lock de sessão do conjunto, em conexão dedicada mantida até o encerramento. Preservar para auditoria após terminar.",
        ),
        sa.Column(
            "heartbeat_em",
            sa.DateTime(timezone=True),
            nullable=True,
            comment="Último sinal conhecido de atividade em UTC, pelo relógio do banco. Configurar frequência e limite de suspeita no ponto 6. Não retomar item apenas por atraso: confirmar que o advisory lock do conjunto está livre, bloquear a linha e reler status antes de registrar interrupção. Não substituir instante legislativo por este horário.",
        ),
        sa.CheckConstraint(
            "chave_recurso ~ '[^[:space:]]'", name="ck_coleta_item_chave_recurso"
        ),
        sa.CheckConstraint(
            "chave_tarefa ~ '^v1:[0-9a-f]{64}$'", name="ck_coleta_item_chave_tarefa"
        ),
        sa.CheckConstraint(
            "jsonb_typeof(parametros) = 'object'", name="ck_coleta_item_parametros"
        ),
        sa.CheckConstraint("recurso ~ '[^[:space:]]'", name="ck_coleta_item_recurso"),
        sa.CheckConstraint(
            "status IN ('pendente', 'em_execucao', 'sucesso', 'falha', 'inconsistente', 'interrompido')",
            name="ck_coleta_item_status",
        ),
        sa.CheckConstraint(
            "worker_id IS NULL OR worker_id ~ '[^[:space:]]'",
            name="ck_coleta_item_worker_id",
        ),
        sa.CheckConstraint(
            "finalizado_em IS NULL OR (iniciado_em IS NOT NULL AND finalizado_em >= iniciado_em)",
            name="ck_coleta_item_finalizado_em",
        ),
        sa.CheckConstraint(
            "heartbeat_em IS NULL OR (iniciado_em IS NOT NULL AND heartbeat_em >= iniciado_em)",
            name="ck_coleta_item_heartbeat_em",
        ),
        sa.CheckConstraint(
            "origem_item_id IS NULL OR origem_item_id <> id",
            name="ck_coleta_item_origem_item_id",
        ),
        sa.CheckConstraint(
            "registros_atualizados >= 0", name="ck_coleta_item_registros_atualizados"
        ),
        sa.CheckConstraint(
            "registros_desativados >= 0", name="ck_coleta_item_registros_desativados"
        ),
        sa.CheckConstraint(
            "registros_inseridos >= 0", name="ck_coleta_item_registros_inseridos"
        ),
        sa.CheckConstraint(
            "registros_recebidos >= 0", name="ck_coleta_item_registros_recebidos"
        ),
        sa.ForeignKeyConstraint(
            ["execucao_id"],
            ["coleta_execucao.id"],
            name="fk_coleta_item_execucao_id",
            onupdate="NO ACTION",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["origem_item_id"],
            ["coleta_item.id"],
            name="fk_coleta_item_origem_item_id",
            onupdate="NO ACTION",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_coleta_item")),
        comment="Unidade completa de trabalho com identidade imutável e unicidade por execução/chave_tarefa. Reserva exige bloqueio curto de linha (FOR UPDATE SKIP LOCKED) e advisory lock exclusivo de sessão por conjunto de escrita, inclusive entre execuções com filtros diferentes. Adquirir antes da coleta e manter na mesma conexão dedicada até encerrar; não manter transação de banco aberta durante HTTP. Se a conexão se perder, descartar a autorização e não publicar por outra conexão. Respostas e diagnósticos são persistidos fora da transação legislativa; publicação dos dados, contadores, marca das respostas e sucesso é atômica. Retomada cria novo item ligado à origem em nova execução e busca o conjunto desde a primeira página, sem misturar respostas de momentos diferentes. Só repetir chamadas transitórias no mesmo item enquanto sua propriedade estiver mantida; limites e intervalos ficam no ponto 6.",
    )
    op.create_index(
        "ix_coleta_item_execucao_status",
        "coleta_item",
        ["execucao_id", "status"],
        unique=False,
    )
    op.create_index(
        "ix_coleta_item_origem", "coleta_item", ["origem_item_id"], unique=False
    )
    op.create_index(
        "ix_coleta_item_recurso_chave",
        "coleta_item",
        ["recurso", "chave_recurso"],
        unique=False,
    )
    op.create_index(
        "ix_coleta_item_status_heartbeat",
        "coleta_item",
        ["status", "heartbeat_em"],
        unique=False,
    )
    op.create_index(
        "uq_coleta_item_execucao_tarefa",
        "coleta_item",
        ["execucao_id", "chave_tarefa"],
        unique=True,
    )
    op.create_table(
        "parlamentar_historico",
        sa.Column(
            "id",
            sa.Integer(),
            sa.Identity(always=False),
            autoincrement=True,
            nullable=False,
            comment="Identificador local; a API não fornece ID próprio para cada evento de histórico.",
        ),
        sa.Column("parlamentar_id", sa.Integer(), nullable=False),
        sa.Column(
            "legislatura_id",
            sa.Integer(),
            nullable=False,
            comment="idLegislatura informado no evento; preservar mesmo quando a data divergir do período cadastrado.",
        ),
        sa.Column(
            "data_hora",
            sa.DateTime(timezone=True),
            nullable=True,
            comment="Instante de dataHora normalizado para UTC. Preencher somente com offset explícito válido da fonte ou fuso de origem confirmado e documentado para este campo e período. Sem confirmação, manter SQL NULL e preservar data_hora_original. Não assumir UTC, horário de Brasília ou deslocamento fixo para valores sem offset. Quando aplicável, usar as regras históricas da região IANA confirmada; horários ambíguos ou inexistentes sem resolução também permanecem nulos. Configurar conexão e serialização em UTC; TIMESTAMPTZ preserva o instante, não o nome do fuso original. Não usar o horário de coleta como substituto.",
        ),
        sa.Column(
            "data_hora_original",
            sa.Text(),
            nullable=True,
            comment="Valor textual original de dataHora da API, preservado exatamente como recebido, inclusive precisão e eventual offset. Não acrescentar Z, offset, horário ou fuso. Ausência na fonte permanece SQL NULL quando permitida; não substituir pelo horário de coleta. O campo data_hora guarda somente o instante convertido quando o fuso é confirmado.",
        ),
        sa.Column(
            "partido_id",
            sa.Integer(),
            nullable=True,
            comment="FK opcional obtida de uriPartido quando disponível e validada. Não inferir apenas pela sigla nem substituir a sigla original pelo cadastro atual.",
        ),
        sa.Column(
            "uri_partido",
            sa.Text(),
            nullable=True,
            comment="uriPartido original, preservada para rastrear valores ausentes ou divergências entre URI e sigla.",
        ),
        sa.Column(
            "sigla_partido",
            sa.String(length=255),
            nullable=True,
            comment="siglaPartido original do evento, independente do nome ou da sigla atual no cadastro de partidos.",
        ),
        sa.Column(
            "sigla_uf",
            sa.String(length=2),
            nullable=True,
            comment="siglaUf informada no evento.",
        ),
        sa.Column(
            "nome",
            sa.String(length=255),
            nullable=True,
            comment="Nome parlamentar informado no evento.",
        ),
        sa.Column(
            "nome_eleitoral",
            sa.String(length=255),
            nullable=True,
            comment="nomeEleitoral informado no evento.",
        ),
        sa.Column(
            "url_foto", sa.Text(), nullable=True, comment="urlFoto informada no evento."
        ),
        sa.Column(
            "email",
            sa.String(length=255),
            nullable=True,
            comment="E-mail informado no evento; pode ser nulo.",
        ),
        sa.Column(
            "situacao",
            sa.Text(),
            nullable=True,
            comment="Situação informada pela fonte; pode ser nula. Não presumir exercício do mandato em todo evento.",
        ),
        sa.Column(
            "condicao_eleitoral",
            sa.Text(),
            nullable=True,
            comment="condicaoEleitoral informada pela fonte; pode ser nula.",
        ),
        sa.Column(
            "descricao_status",
            sa.Text(),
            nullable=True,
            comment="descricaoStatus original do evento, como posse, alteração de partido ou término da legislatura.",
        ),
        sa.Column(
            "chave_coleta",
            sa.Text(),
            nullable=False,
            comment="Identificação técnica no escopo do parlamentar: assinatura determinística do conteúdo original completo do evento mais número da ocorrência entre conteúdos idênticos. Canonicalizar os valores da fonte e a ordem das propriedades sem depender da posição geral dos itens na resposta; preservar diferenças dos valores originais. Excluir campos derivados, como instante convertido para UTC, metadados locais e ativo. Ocorrências idênticas recebem chaves distintas, preservando sua quantidade. Não presumir ID estável de evento na API.",
        ),
        sa.Column(
            "ativo",
            sa.Boolean(),
            server_default=sa.text("true"),
            nullable=False,
            comment="true quando o registro integra o conjunto atual validado da fonte; false para versões ou registros anteriormente recebidos que deixaram esse conjunto. Não significa exercício de mandato, presença, validade jurídica ou cancelamento de voto. Reativar se o mesmo registro reaparecer em resposta completa validada.",
        ),
        sa.CheckConstraint(
            "chave_coleta ~ '[^[:space:]]'",
            name="ck_parlamentar_historico_chave_coleta",
        ),
        sa.ForeignKeyConstraint(
            ["legislatura_id"],
            ["legislatura.id"],
            name="fk_parlamentar_historico_legislatura_id",
            onupdate="NO ACTION",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["parlamentar_id"],
            ["parlamentar.id"],
            name="fk_parlamentar_historico_parlamentar_id",
            onupdate="NO ACTION",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["partido_id"],
            ["partido.id"],
            name="fk_parlamentar_historico_partido_id",
            onupdate="NO ACTION",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_parlamentar_historico")),
        comment="Eventos de /deputados/{id}/historico, preservados como registros da fonte, não como intervalos prontos de exercício. Não assumir unicidade por parlamentar, legislatura e data/hora. A chave_coleta distingue conteúdo e ocorrência; correções de conteúdo podem gerar nova chave, com a versão anterior marcada como inativa. Confirmar fuso posteriormente não altera a chave. Ordenar explicitamente as consultas, preservando horários originais quando o instante UTC não é conhecido. Reconciliar o conjunto atual apenas após obter e validar a resposta completa, incluindo todas as páginas quando houver. Falha, resposta parcial, colisão ambígua ou inconsistência preservam o estado anterior do conjunto. Lista vazia só pode desativar registros após passar pelas regras de validação de completude e consistência. Registros que deixam de integrar o conjunto validado são marcados como ativo=false, sem exclusão física automática. Registros que reaparecem são reativados. Consultas de dados atuais devem filtrar ativo=true; registros inativos não devem ser contados como eventos ou votos atuais.",
    )
    op.create_index(
        "ix_parlamentar_historico_consulta",
        "parlamentar_historico",
        ["parlamentar_id", "legislatura_id", "data_hora"],
        unique=False,
    )
    op.create_index(
        "ix_parlamentar_historico_legislatura_id",
        "parlamentar_historico",
        ["legislatura_id"],
        unique=False,
    )
    op.create_index(
        "ix_parlamentar_historico_partido_id",
        "parlamentar_historico",
        ["partido_id"],
        unique=False,
    )
    op.create_index(
        "uq_parlamentar_historico_chave_coleta",
        "parlamentar_historico",
        ["parlamentar_id", "chave_coleta"],
        unique=True,
    )
    op.create_table(
        "parlamentar_legislatura",
        sa.Column(
            "id",
            sa.Integer(),
            sa.Identity(always=False),
            autoincrement=True,
            nullable=False,
        ),
        sa.Column("parlamentar_id", sa.Integer(), nullable=False),
        sa.Column("legislatura_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["legislatura_id"],
            ["legislatura.id"],
            name="fk_parlamentar_legislatura_legislatura_id",
            onupdate="NO ACTION",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["parlamentar_id"],
            ["parlamentar.id"],
            name="fk_parlamentar_legislatura_parlamentar_id",
            onupdate="NO ACTION",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_parlamentar_legislatura")),
        comment="Associação única entre deputado e legislatura. Não representa, por si só, exercício contínuo do mandato. A listagem /deputados?idLegislatura={id} pode repetir o deputado.",
    )
    op.create_index(
        "ix_parlamentar_legislatura_legislatura_id",
        "parlamentar_legislatura",
        ["legislatura_id"],
        unique=False,
    )
    op.create_index(
        "uq_parlamentar_legislatura",
        "parlamentar_legislatura",
        ["parlamentar_id", "legislatura_id"],
        unique=True,
    )
    op.create_table(
        "proposicao_autor",
        sa.Column(
            "id",
            sa.Integer(),
            sa.Identity(always=False),
            autoincrement=True,
            nullable=False,
        ),
        sa.Column("proposicao_id", sa.Integer(), nullable=False),
        sa.Column(
            "parlamentar_id",
            sa.Integer(),
            nullable=True,
            comment="ID extraído de uri_autor somente quando ela identifica um deputado da Câmara e o vínculo é validado. Nulo para autores institucionais ou não identificados; não inferir por nome.",
        ),
        sa.Column("nome", sa.Text(), nullable=False),
        sa.Column("tipo", sa.Text(), nullable=False),
        sa.Column("ordem_assinatura", sa.Integer(), nullable=False),
        sa.Column(
            "proponente",
            sa.Boolean(),
            nullable=False,
            comment="Indicador proponente da API. Converter explicitamente os valores 0 e 1 para BOOLEAN; não usar conversão genérica de texto para booleano nem presumir valor quando ausente.",
        ),
        sa.Column(
            "uri_autor",
            sa.Text(),
            nullable=True,
            comment="uri original de /proposicoes/{id}/autores. Pode identificar deputado, órgão ou outra entidade; pode estar ausente. Não associar parlamentar apenas pelo nome.",
        ),
        sa.Column(
            "cod_tipo",
            sa.Integer(),
            nullable=True,
            comment="codTipo do autor na API, preservado além da descrição em tipo. Opcional para registros sem identificação completa.",
        ),
        sa.ForeignKeyConstraint(
            ["parlamentar_id"],
            ["parlamentar.id"],
            name="fk_proposicao_autor_parlamentar_id_parlamentar",
            onupdate="NO ACTION",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["proposicao_id"],
            ["proposicao.id"],
            name="fk_proposicao_autor_ proposicao_id_proposicao",
            onupdate="NO ACTION",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_proposicao_autor")),
        comment="Autores de /proposicoes/{id}/autores. O par (proposicao_id, ordem_assinatura) é uma chave operacional. Validar a resposta completa antes de atualizar: se houver repetição da ordem com conteúdos conflitantes, registrar a inconsistência e preservar o conjunto anterior, sem sobrescrever arbitrariamente. Não identificar pessoas apenas por nome.",
    )
    op.create_index(
        "ix_proposicao_autor_parlamentar_id",
        "proposicao_autor",
        ["parlamentar_id"],
        unique=False,
    )
    op.create_index(
        "proposicao_autor_index_0",
        "proposicao_autor",
        ["proposicao_id", "ordem_assinatura"],
        unique=True,
    )
    op.create_table(
        "proposicao_relacionada",
        sa.Column(
            "id",
            sa.Integer(),
            sa.Identity(always=False),
            autoincrement=True,
            nullable=False,
            comment="Identificador local da associação.",
        ),
        sa.Column(
            "proposicao_id",
            sa.Integer(),
            nullable=False,
            comment="ID da proposição cujo endpoint /proposicoes/{id}/relacionadas foi consultado; origem da relação observada.",
        ),
        sa.Column(
            "proposicao_relacionada_id",
            sa.Integer(),
            nullable=False,
            comment="ID da proposição retornada pelo endpoint; destino da relação observada.",
        ),
        sa.ForeignKeyConstraint(
            ["proposicao_id"],
            ["proposicao.id"],
            name="fk_proposicao_relacionada_proposicao_id",
            onupdate="NO ACTION",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["proposicao_relacionada_id"],
            ["proposicao.id"],
            name="fk_proposicao_relacionada_proposicao_relacionada_id",
            onupdate="NO ACTION",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_proposicao_relacionada")),
        comment="Associação dirigida entre proposições conforme /proposicoes/{id}/relacionadas. Preservar origem e destino da consulta, sem gerar associação inversa automaticamente. A fonte não informa o tipo específico da relação: não inferir apensação ou substituição pelo tipo da proposição. A coleta pode precisar buscar proposições fora do período inicial para resolver as FKs. Lista vazia não equivale a ausência de vínculos em outros campos ou fontes.",
    )
    op.create_index(
        "ix_proposicao_relacionada_proposicao_relacionada_id",
        "proposicao_relacionada",
        ["proposicao_relacionada_id"],
        unique=False,
    )
    op.create_index(
        "uq_proposicao_relacionada",
        "proposicao_relacionada",
        ["proposicao_id", "proposicao_relacionada_id"],
        unique=True,
    )
    op.create_table(
        "proposicao_tema",
        sa.Column(
            "id",
            sa.Integer(),
            sa.Identity(always=False),
            autoincrement=True,
            nullable=False,
        ),
        sa.Column("proposicao_id", sa.Integer(), nullable=False),
        sa.Column("cod_tema", sa.Integer(), nullable=False),
        sa.Column("relevancia", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["cod_tema"],
            ["tema.cod"],
            name="fk_proposicao_tema_cod_tema_tema",
            onupdate="NO ACTION",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["proposicao_id"],
            ["proposicao.id"],
            name="fk_proposicao_id_proposicao_tema",
            onupdate="NO ACTION",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_proposicao_tema")),
    )
    op.create_index(
        "ix_proposicao_tema_cod_tema", "proposicao_tema", ["cod_tema"], unique=False
    )
    op.create_index(
        "proposicao_tema_index_0",
        "proposicao_tema",
        ["proposicao_id", "cod_tema"],
        unique=True,
    )
    op.create_table(
        "proposicao_tramitacao",
        sa.Column(
            "id",
            sa.Integer(),
            sa.Identity(always=False),
            autoincrement=True,
            nullable=False,
        ),
        sa.Column("proposicao_id", sa.Integer(), nullable=False),
        sa.Column(
            "sequencia",
            sa.Integer(),
            nullable=False,
            comment="sequencia fornecida pela API, usada com proposicao_id como chave operacional. Pode conter lacunas e não determina a ordem cronológica. Estabilidade após correções da fonte ainda não garantida documentalmente.",
        ),
        sa.Column(
            "data_hora",
            sa.DateTime(timezone=True),
            nullable=True,
            comment="Instante de dataHora normalizado para UTC. Preencher somente com offset explícito válido da fonte ou fuso de origem confirmado e documentado para este campo e período. Sem confirmação, manter SQL NULL e preservar data_hora_original. Não assumir UTC, horário de Brasília ou deslocamento fixo para valores sem offset. Quando aplicável, usar as regras históricas da região IANA confirmada; horários ambíguos ou inexistentes sem resolução também permanecem nulos. Configurar conexão e serialização em UTC; TIMESTAMPTZ preserva o instante, não o nome do fuso original. Não usar o horário de coleta como substituto.",
        ),
        sa.Column(
            "data_hora_original",
            sa.Text(),
            nullable=False,
            comment="Valor textual original de dataHora da API, preservado exatamente como recebido, inclusive precisão e eventual offset. Não acrescentar Z, offset, horário ou fuso. Ausência na fonte permanece SQL NULL quando permitida; não substituir pelo horário de coleta. O campo data_hora guarda somente o instante convertido quando o fuso é confirmado.",
        ),
        sa.Column("sigla_orgao", sa.String(length=255), nullable=False),
        sa.Column(
            "uri_orgao",
            sa.Text(),
            nullable=True,
            comment="uriOrgao original da API da Câmara, preservada além da sigla para identificar o órgão.",
        ),
        sa.Column("regime", sa.Text(), nullable=True),
        sa.Column("cod_tipo_tramitacao", sa.String(length=255), nullable=False),
        sa.Column("descricao_tramitacao", sa.Text(), nullable=False),
        sa.Column(
            "cod_situacao",
            sa.Integer(),
            nullable=True,
            comment="codSituacao da API. Pode ser nulo, como observado em tramitações de pareceres; preservar a ausência sem inventar valor substituto.",
        ),
        sa.Column(
            "descricao_situacao",
            sa.Text(),
            nullable=True,
            comment="descricaoSituacao da API. Pode ser nulo, como observado em tramitações de pareceres; preservar a ausência sem inventar valor substituto.",
        ),
        sa.Column("despacho", sa.Text(), nullable=True),
        sa.Column("ambito", sa.String(length=255), nullable=True),
        sa.Column("apreciacao", sa.Text(), nullable=True),
        sa.Column(
            "ultimo_relator_id",
            sa.Integer(),
            nullable=True,
            comment="ID extraído de uriUltimoRelator quando disponível e validado. A fonte informa o último relator; não representa identificação garantida do relator responsável por este evento.",
        ),
        sa.Column("url", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(
            ["proposicao_id"],
            ["proposicao.id"],
            name="fk_proposicao_id_proposicao_tramitacao",
            onupdate="NO ACTION",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["ultimo_relator_id"],
            ["parlamentar.id"],
            name="fk_parlamentar_id_proposicao_tramitacao",
            onupdate="NO ACTION",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_proposicao_tramitacao")),
        comment="Histórico de /proposicoes/{id}/tramitacoes. A chave (proposicao_id, sequencia) é operacional, validada nas amostras consultadas, sem garantia documental de estabilidade após correções. Na atualização, consultar o histórico completo, validar sequências repetidas e atualizar registros existentes para capturar correções. Em colisão ambígua, registrar a inconsistência e preservar os dados anteriores da proposição. Não usar apenas a maior sequência como ponto de retomada nem excluir registros ausentes automaticamente.",
    )
    op.create_index(
        "ix_proposicao_tramitacao_ultimo_relator_id",
        "proposicao_tramitacao",
        ["ultimo_relator_id"],
        unique=False,
    )
    op.create_index(
        "uq_proposicao_tramitacao_sequencia",
        "proposicao_tramitacao",
        ["proposicao_id", "sequencia"],
        unique=True,
    )
    op.create_table(
        "votacao_objeto",
        sa.Column(
            "id",
            sa.Integer(),
            sa.Identity(always=False),
            autoincrement=True,
            nullable=False,
        ),
        sa.Column(
            "votacao_id",
            sa.String(length=255),
            nullable=False,
            comment="ID alfanumérico da votação na API da Câmara.",
        ),
        sa.Column(
            "proposicao_id",
            sa.Integer(),
            nullable=False,
            comment="ID da proposição na API da Câmara.",
        ),
        sa.ForeignKeyConstraint(
            ["proposicao_id"],
            ["proposicao.id"],
            name="fk_votacao_objeto_proposicao_id",
            onupdate="NO ACTION",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["votacao_id"],
            ["votacao.id"],
            name="fk_votacao_objeto_votacao_id",
            onupdate="NO ACTION",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_votacao_objeto")),
        comment="Associação muitos-para-muitos entre votação e proposições listadas em objetosPossiveis de /votacoes/{id}. Cada registro é um candidato a objeto da votação, não uma confirmação. Preservar todos os candidatos recebidos, mesmo quando houver apenas um.",
    )
    op.create_index(
        "ix_votacao_objeto_proposicao_id",
        "votacao_objeto",
        ["proposicao_id"],
        unique=False,
    )
    op.create_index(
        "uq_votacao_objeto",
        "votacao_objeto",
        ["votacao_id", "proposicao_id"],
        unique=True,
    )
    op.create_table(
        "votacao_proposicao",
        sa.Column(
            "id",
            sa.Integer(),
            sa.Identity(always=False),
            autoincrement=True,
            nullable=False,
        ),
        sa.Column(
            "votacao_id",
            sa.String(length=255),
            nullable=False,
            comment="ID alfanumérico da votação na API da Câmara.",
        ),
        sa.Column(
            "proposicao_id",
            sa.Integer(),
            nullable=False,
            comment="ID da proposição na API da Câmara.",
        ),
        sa.ForeignKeyConstraint(
            ["proposicao_id"],
            ["proposicao.id"],
            name="fk_votacao_proposicao_proposicao_id",
            onupdate="NO ACTION",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["votacao_id"],
            ["votacao.id"],
            name="fk_votacao_proposicao_votacao_id",
            onupdate="NO ACTION",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_votacao_proposicao")),
        comment="Associação muitos-para-muitos entre votação e proposições listadas em proposicoesAfetadas de /votacoes/{id}. Representa proposições afetadas, independentemente dos possíveis objetos. Uma proposição pode constar nas duas associações. Não inferir a associação pelo ID da votação.",
    )
    op.create_index(
        "ix_votacao_proposicao_proposicao_id",
        "votacao_proposicao",
        ["proposicao_id"],
        unique=False,
    )
    op.create_index(
        "uq_votacao_proposicao",
        "votacao_proposicao",
        ["votacao_id", "proposicao_id"],
        unique=True,
    )
    op.create_table(
        "voto",
        sa.Column(
            "id",
            sa.Integer(),
            sa.Identity(always=False),
            autoincrement=True,
            nullable=False,
        ),
        sa.Column("votacao_id", sa.String(length=255), nullable=False),
        sa.Column(
            "parlamentar_id",
            sa.Integer(),
            nullable=True,
            comment="ID de deputado_.id quando disponível e validado. Pode ser nulo em registros históricos sem identificação completa. Preservar nome e URI originais; não associar automaticamente pelo nome.",
        ),
        sa.Column(
            "tipo_voto",
            sa.String(length=255),
            nullable=False,
            comment="tipoVoto original da API, como Sim, Não, Abstenção, Obstrução ou Artigo 17. Preservar outros valores recebidos sem restringir a uma lista fechada. Não gerar voto de ausência para deputados não listados.",
        ),
        sa.Column(
            "data_registro_voto",
            sa.DateTime(timezone=True),
            nullable=True,
            comment="Instante de dataRegistroVoto normalizado para UTC. Preencher somente com offset explícito válido da fonte ou fuso de origem confirmado e documentado para este campo e período. Sem confirmação, manter SQL NULL e preservar data_registro_voto_original. Não assumir UTC, horário de Brasília ou deslocamento fixo para valores sem offset. Quando aplicável, usar as regras históricas da região IANA confirmada; horários ambíguos ou inexistentes sem resolução também permanecem nulos. Configurar conexão e serialização em UTC; TIMESTAMPTZ preserva o instante, não o nome do fuso original. Não usar o horário de coleta como substituto.",
        ),
        sa.Column(
            "data_registro_voto_original",
            sa.Text(),
            nullable=False,
            comment="Valor textual original de dataRegistroVoto da API, preservado exatamente como recebido, inclusive precisão e eventual offset. Não acrescentar Z, offset, horário ou fuso. Ausência na fonte permanece SQL NULL quando permitida; não substituir pelo horário de coleta. O campo data_registro_voto guarda somente o instante convertido quando o fuso é confirmado.",
        ),
        sa.Column(
            "nome_parlamentar",
            sa.String(length=255),
            nullable=True,
            comment="deputado_.nome original recebido com o voto. Preservar independentemente do nome mais recente no cadastro do parlamentar.",
        ),
        sa.Column(
            "uri_parlamentar",
            sa.Text(),
            nullable=True,
            comment="deputado_.uri original recebido com o voto; opcional para registros com identificação incompleta.",
        ),
        sa.Column(
            "sigla_partido",
            sa.String(length=255),
            nullable=True,
            comment="deputado_.siglaPartido original recebido com o voto. Não substituir pelo partido atual do parlamentar nem inferir valor ausente.",
        ),
        sa.Column(
            "uri_partido",
            sa.Text(),
            nullable=True,
            comment="deputado_.uriPartido original recebido com o voto. Preservar mesmo quando houver divergência em relação à sigla ou cadastro de partidos.",
        ),
        sa.Column(
            "sigla_uf",
            sa.String(length=2),
            nullable=True,
            comment="deputado_.siglaUf original recebido com o voto. Não substituir pela UF atual do parlamentar.",
        ),
        sa.Column(
            "legislatura_id",
            sa.Integer(),
            nullable=True,
            comment="deputado_.idLegislatura recebido com o voto, quando disponível. Vínculo opcional com legislatura; não inferir automaticamente por data ou cadastro atual.",
        ),
        sa.Column(
            "chave_coleta",
            sa.Text(),
            nullable=False,
            comment="Identificação técnica no escopo da votação, com namespaces distintos: para parlamentar identificado, usar o ID do deputado na fonte; sem identificação, usar assinatura determinística do conteúdo original completo do registro mais número da ocorrência entre conteúdos idênticos. Não identificar pessoas por nome. Canonicalizar propriedades sem depender da posição geral dos itens; preservar valores originais e excluir instante convertido para UTC, metadados locais e ativo. Preservar a quantidade de ocorrências idênticas. Se uma identificação antes ausente for resolvida pela fonte, reconciliar as versões para não contá-las simultaneamente.",
        ),
        sa.Column(
            "ativo",
            sa.Boolean(),
            server_default=sa.text("true"),
            nullable=False,
            comment="true quando o registro integra o conjunto atual validado da fonte; false para versões ou registros anteriormente recebidos que deixaram esse conjunto. Não significa exercício de mandato, presença, validade jurídica ou cancelamento de voto. Reativar se o mesmo registro reaparecer em resposta completa validada.",
        ),
        sa.CheckConstraint(
            "chave_coleta ~ '[^[:space:]]'", name="ck_voto_chave_coleta"
        ),
        sa.ForeignKeyConstraint(
            ["legislatura_id"],
            ["legislatura.id"],
            name="fk_voto_legislatura_id",
            onupdate="NO ACTION",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["parlamentar_id"],
            ["parlamentar.id"],
            name="fk_parlamentar_id_voto",
            onupdate="NO ACTION",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["votacao_id"],
            ["votacao.id"],
            name="fk_votacao_id_voto",
            onupdate="NO ACTION",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_voto")),
        comment="Votos de /votacoes/{id}/votos, preservando identificação e contexto da fonte. chave_coleta distingue votos identificados de registros sem ID. O índice único (votacao_id, parlamentar_id) continua impedindo duplicação de deputados identificados; o índice (votacao_id, chave_coleta) cobre também registros sem ID. Atualizar o voto identificado existente quando a fonte corrigir seus dados, preservando sua chave; não inserir segunda linha para o mesmo parlamentar identificado na mesma votação. Ausência na lista não comprova ausência do parlamentar, e existência de votos individuais não define sozinha o tipo de votação. Reconciliar o conjunto atual apenas após obter e validar a resposta completa, incluindo todas as páginas quando houver. Falha, resposta parcial, colisão ambígua ou inconsistência preservam o estado anterior do conjunto. Lista vazia só pode desativar registros após passar pelas regras de validação de completude e consistência. Registros que deixam de integrar o conjunto validado são marcados como ativo=false, sem exclusão física automática. Registros que reaparecem são reativados. Consultas de dados atuais devem filtrar ativo=true; registros inativos não devem ser contados como eventos ou votos atuais.",
    )
    op.create_index("ix_voto_legislatura_id", "voto", ["legislatura_id"], unique=False)
    op.create_index("ix_voto_parlamentar_id", "voto", ["parlamentar_id"], unique=False)
    op.create_index(
        "uq_voto_chave_coleta", "voto", ["votacao_id", "chave_coleta"], unique=True
    )
    op.create_index(
        "voto_index_0", "voto", ["votacao_id", "parlamentar_id"], unique=True
    )
    op.create_table(
        "coleta_requisicao",
        sa.Column(
            "id",
            sa.BigInteger(),
            sa.Identity(always=False),
            autoincrement=True,
            nullable=False,
            comment="Identificador local da tentativa HTTP.",
        ),
        sa.Column(
            "item_id",
            sa.BigInteger(),
            nullable=False,
            comment="Unidade completa de trabalho que motivou a requisição.",
        ),
        sa.Column(
            "numero_tentativa",
            sa.Integer(),
            nullable=False,
            comment="Sequência positiva de cada tentativa HTTP dentro deste item, incluindo páginas diferentes e repetições. Alocar sob propriedade exclusiva do item e garantir unicidade no banco; não é número da página. Uma retomada cria outro item e sua própria sequência, preservando todas as linhas anteriores.",
        ),
        sa.Column(
            "metodo",
            sa.Text(),
            server_default=sa.text("'GET'"),
            nullable=False,
            comment="Método HTTP efetivamente solicitado, em maiúsculas; GET por padrão.",
        ),
        sa.Column(
            "url",
            sa.Text(),
            nullable=False,
            comment="URL solicitada nesta tentativa, preservando o endpoint e a query efetivamente usados. Não registrar credenciais, tokens ou segredos.",
        ),
        sa.Column(
            "parametros",
            postgresql.JSONB(none_as_null=True, astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
            comment="Parâmetros efetivos desta requisição como objeto JSON, incluindo paginação e filtros. Preservar a URL quando houver parâmetros repetidos ou detalhes não representados pelo objeto; não registrar segredos.",
        ),
        sa.Column(
            "iniciado_em",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
            comment="Instante conhecido de início da tentativa; conexão e serialização em UTC. Criar o registro antes da chamada HTTP.",
        ),
        sa.Column(
            "finalizado_em",
            sa.DateTime(timezone=True),
            nullable=True,
            comment="Instante conhecido de encerramento em UTC; nulo enquanto a tentativa não foi encerrada.",
        ),
        sa.Column(
            "status",
            sa.String(length=32),
            server_default=sa.text("'em_execucao'"),
            nullable=False,
            comment="respondida indica resposta HTTP completamente recebida, inclusive 4xx/5xx ou conteúdo inválido; não significa validação nem sucesso do item. falha indica problema de transporte ou execução, podendo existir corpo parcial. interrompida indica tentativa encerrada por parada identificada.",
        ),
        sa.Column(
            "status_http",
            sa.Integer(),
            nullable=True,
            comment="Código HTTP recebido, quando disponível. Nulo quando não houve código recebido; nunca usar zero como substituto.",
        ),
        sa.Column(
            "cabecalhos_resposta",
            postgresql.JSONB(none_as_null=True, astext_type=sa.Text()),
            nullable=True,
            comment="Objeto opcional com cabeçalhos úteis selecionados por lista de permissão: Content-Type, Content-Encoding, ETag, Last-Modified, Retry-After e identificadores de correlação aprovados. Não copiar cookies ou cabeçalhos de autenticação. Nulo quando não recebidos; objeto vazio quando recebidos sem campos selecionados.",
        ),
        sa.Column(
            "corpo_resposta",
            sa.Text(),
            nullable=True,
            comment="Texto recebido, preservado sem interpretar e reserializar o JSON. Pode conter JSON inválido, HTML de erro ou texto vazio. SQL NULL significa corpo não recebido ou não disponível; string vazia é corpo recebido vazio. Não substituir por {} ou []. Em falha de transporte pode haver texto parcial, que não pode ser utilizado na gravação. Preserva texto decodificado, não bytes HTTP ou compressão exatos; uma falha de decodificação deve ser registrada sem fabricar conteúdo.",
        ),
        sa.Column(
            "erro_tipo",
            sa.Text(),
            nullable=True,
            comment="Código ou tipo técnico do erro de comunicação/execução, como timeout ou falha de decodificação; opcional. Erros de validação do conjunto são detalhados em coleta_ocorrencia.",
        ),
        sa.Column(
            "erro_mensagem",
            sa.Text(),
            nullable=True,
            comment="Mensagem técnica da falha, quando houver, sem credenciais ou segredos. Não converter ausência de erro em texto fictício.",
        ),
        sa.Column(
            "utilizada_na_gravacao",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
            comment="true somente para respostas completas e validadas selecionadas como entrada de uma gravação confirmada do item, mesmo sem mudanças nos dados. Confirmar esta marcação junto com dados, contadores de escrita e sucesso do item, na mesma transação. Tentativas descartadas, respostas parciais ou não validadas permanecem false. Consistência com o estado do item e com o conjunto de páginas deve ser garantida pelo coletor.",
        ),
        sa.CheckConstraint(
            "NOT utilizada_na_gravacao OR status = 'respondida'",
            name="ck_coleta_requisicao_utilizada_na_gravacao",
        ),
        sa.CheckConstraint(
            "jsonb_typeof(cabecalhos_resposta) = 'object'",
            name="ck_coleta_requisicao_cabecalhos_resposta",
        ),
        sa.CheckConstraint(
            "jsonb_typeof(parametros) = 'object'",
            name="ck_coleta_requisicao_parametros",
        ),
        sa.CheckConstraint(
            "metodo ~ '[^[:space:]]'", name="ck_coleta_requisicao_metodo"
        ),
        sa.CheckConstraint(
            "status IN ('em_execucao', 'respondida', 'falha', 'interrompida')",
            name="ck_coleta_requisicao_status",
        ),
        sa.CheckConstraint("url ~ '[^[:space:]]'", name="ck_coleta_requisicao_url"),
        sa.CheckConstraint(
            "finalizado_em IS NULL OR finalizado_em >= iniciado_em",
            name="ck_coleta_requisicao_finalizado_em",
        ),
        sa.CheckConstraint(
            "numero_tentativa > 0", name="ck_coleta_requisicao_numero_tentativa"
        ),
        sa.CheckConstraint(
            "status_http BETWEEN 100 AND 599", name="ck_coleta_requisicao_status_http"
        ),
        sa.ForeignKeyConstraint(
            ["item_id"],
            ["coleta_item.id"],
            name="fk_coleta_requisicao_item_id",
            onupdate="NO ACTION",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_coleta_requisicao")),
        comment="Uma linha por tentativa HTTP vinculada ao item que a executou. Paginação e repetições transitórias geram novas linhas, sem sobrescrever anteriores. Persistir resposta e diagnóstico fora da transação legislativa para sobreviver ao rollback. O item possui proprietário exclusivo; não emitir novas tentativas nem marcar utilização após perder a sessão que mantém o lock. Retomada integral em novo item não reutiliza implicitamente páginas anteriores. Reprocessamento offline futuro exige seleção explícita de conjunto completo e vínculo de proveniência, ainda não implementados.",
    )
    op.create_index(
        "uq_coleta_requisicao_item_tentativa",
        "coleta_requisicao",
        ["item_id", "numero_tentativa"],
        unique=True,
    )
    op.create_table(
        "coleta_ocorrencia",
        sa.Column(
            "id",
            sa.BigInteger(),
            sa.Identity(always=False),
            autoincrement=True,
            nullable=False,
            comment="Identificador local da ocorrência de processamento.",
        ),
        sa.Column(
            "execucao_id",
            sa.BigInteger(),
            nullable=False,
            comment="Rodada à qual a ocorrência pertence, inclusive quando ainda não existe item associado.",
        ),
        sa.Column(
            "item_id",
            sa.BigInteger(),
            nullable=True,
            comment="Item associado quando houver. Deve pertencer à execucao_id informada; validar na implementação antes de gravar.",
        ),
        sa.Column(
            "requisicao_id",
            sa.BigInteger(),
            nullable=True,
            comment="Tentativa HTTP associada quando aplicável. Se preenchida, item_id também deve ser preenchido e corresponder ao item da requisição; o item deve pertencer à execução. FKs simples não garantem sozinhas essa consistência entre três tabelas; implementar validação transacional ou restrições adicionais na geração SQL/migrations.",
        ),
        sa.Column(
            "registrado_em",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
            comment="Instante conhecido de registro da ocorrência, com conexão e serialização em UTC.",
        ),
        sa.Column(
            "nivel",
            sa.String(length=32),
            nullable=False,
            comment="Severidade operacional da ocorrência; não equivale automaticamente ao status final do item ou execução.",
        ),
        sa.Column(
            "etapa",
            sa.String(length=32),
            nullable=False,
            comment="Etapa em que ocorreu o evento ou problema.",
        ),
        sa.Column(
            "codigo",
            sa.Text(),
            nullable=False,
            comment="Código estável para classificação do evento, por exemplo sequencia_conflitante. Catálogo de códigos será definido na implementação.",
        ),
        sa.Column(
            "mensagem",
            sa.Text(),
            nullable=False,
            comment="Descrição legível do problema ou decisão, sem credenciais ou segredos.",
        ),
        sa.Column(
            "detalhes",
            postgresql.JSONB(none_as_null=True, astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
            comment="Contexto estruturado para investigar o evento: identificadores, campos conflitantes ou motivo de descarte, sem duplicar o corpo completo da resposta nem registrar segredos.",
        ),
        sa.CheckConstraint(
            "codigo ~ '[^[:space:]]'", name="ck_coleta_ocorrencia_codigo"
        ),
        sa.CheckConstraint(
            "etapa IN ('comunicacao', 'interpretacao', 'validacao', 'gravacao')",
            name="ck_coleta_ocorrencia_etapa",
        ),
        sa.CheckConstraint(
            "jsonb_typeof(detalhes) = 'object'", name="ck_coleta_ocorrencia_detalhes"
        ),
        sa.CheckConstraint(
            "mensagem ~ '[^[:space:]]'", name="ck_coleta_ocorrencia_mensagem"
        ),
        sa.CheckConstraint(
            "nivel IN ('informacao', 'aviso', 'erro')",
            name="ck_coleta_ocorrencia_nivel",
        ),
        sa.CheckConstraint(
            "requisicao_id IS NULL OR item_id IS NOT NULL",
            name="ck_coleta_ocorrencia_requisicao_id",
        ),
        sa.ForeignKeyConstraint(
            ["execucao_id"],
            ["coleta_execucao.id"],
            name="fk_coleta_ocorrencia_execucao_id",
            onupdate="NO ACTION",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["item_id"],
            ["coleta_item.id"],
            name="fk_coleta_ocorrencia_item_id",
            onupdate="NO ACTION",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["requisicao_id"],
            ["coleta_requisicao.id"],
            name="fk_coleta_ocorrencia_requisicao_id",
            onupdate="NO ACTION",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_coleta_ocorrencia")),
        comment="Ocorrências de comunicação, interpretação, validação ou gravação, inclusive decisões sobre dados inconsistentes após HTTP 200. Permite registrar problemas gerais da rodada ou vinculados a item e requisição. Registrar o diagnóstico em transação independente da gravação legislativa; se houver rollback, persistir a ocorrência fora da transação revertida. A presença de um erro não determina sozinha a agregação de status, pois uma tentativa pode ser recuperada. Validar que execução, item e requisição pertencem ao mesmo contexto antes de gravar; a expressão CHECK cobre apenas a obrigatoriedade local de item quando há requisição.",
    )
    op.create_index(
        "ix_coleta_ocorrencia_execucao_registrado",
        "coleta_ocorrencia",
        ["execucao_id", "registrado_em"],
        unique=False,
    )
    op.create_index(
        "ix_coleta_ocorrencia_item_id", "coleta_ocorrencia", ["item_id"], unique=False
    )
    op.create_index(
        "ix_coleta_ocorrencia_requisicao_id",
        "coleta_ocorrencia",
        ["requisicao_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_coleta_ocorrencia_requisicao_id", table_name="coleta_ocorrencia")
    op.drop_index("ix_coleta_ocorrencia_item_id", table_name="coleta_ocorrencia")
    op.drop_index(
        "ix_coleta_ocorrencia_execucao_registrado", table_name="coleta_ocorrencia"
    )
    op.drop_table("coleta_ocorrencia")
    op.drop_index("uq_coleta_requisicao_item_tentativa", table_name="coleta_requisicao")
    op.drop_table("coleta_requisicao")
    op.drop_index("voto_index_0", table_name="voto")
    op.drop_index("uq_voto_chave_coleta", table_name="voto")
    op.drop_index("ix_voto_parlamentar_id", table_name="voto")
    op.drop_index("ix_voto_legislatura_id", table_name="voto")
    op.drop_table("voto")
    op.drop_index("uq_votacao_proposicao", table_name="votacao_proposicao")
    op.drop_index(
        "ix_votacao_proposicao_proposicao_id", table_name="votacao_proposicao"
    )
    op.drop_table("votacao_proposicao")
    op.drop_index("uq_votacao_objeto", table_name="votacao_objeto")
    op.drop_index("ix_votacao_objeto_proposicao_id", table_name="votacao_objeto")
    op.drop_table("votacao_objeto")
    op.drop_index(
        "uq_proposicao_tramitacao_sequencia", table_name="proposicao_tramitacao"
    )
    op.drop_index(
        "ix_proposicao_tramitacao_ultimo_relator_id", table_name="proposicao_tramitacao"
    )
    op.drop_table("proposicao_tramitacao")
    op.drop_index("proposicao_tema_index_0", table_name="proposicao_tema")
    op.drop_index("ix_proposicao_tema_cod_tema", table_name="proposicao_tema")
    op.drop_table("proposicao_tema")
    op.drop_index("uq_proposicao_relacionada", table_name="proposicao_relacionada")
    op.drop_index(
        "ix_proposicao_relacionada_proposicao_relacionada_id",
        table_name="proposicao_relacionada",
    )
    op.drop_table("proposicao_relacionada")
    op.drop_index("proposicao_autor_index_0", table_name="proposicao_autor")
    op.drop_index("ix_proposicao_autor_parlamentar_id", table_name="proposicao_autor")
    op.drop_table("proposicao_autor")
    op.drop_index("uq_parlamentar_legislatura", table_name="parlamentar_legislatura")
    op.drop_index(
        "ix_parlamentar_legislatura_legislatura_id",
        table_name="parlamentar_legislatura",
    )
    op.drop_table("parlamentar_legislatura")
    op.drop_index(
        "uq_parlamentar_historico_chave_coleta", table_name="parlamentar_historico"
    )
    op.drop_index(
        "ix_parlamentar_historico_partido_id", table_name="parlamentar_historico"
    )
    op.drop_index(
        "ix_parlamentar_historico_legislatura_id", table_name="parlamentar_historico"
    )
    op.drop_index(
        "ix_parlamentar_historico_consulta", table_name="parlamentar_historico"
    )
    op.drop_table("parlamentar_historico")
    op.drop_index("uq_coleta_item_execucao_tarefa", table_name="coleta_item")
    op.drop_index("ix_coleta_item_status_heartbeat", table_name="coleta_item")
    op.drop_index("ix_coleta_item_recurso_chave", table_name="coleta_item")
    op.drop_index("ix_coleta_item_origem", table_name="coleta_item")
    op.drop_index("ix_coleta_item_execucao_status", table_name="coleta_item")
    op.drop_table("coleta_item")
    op.drop_table("votacao")
    op.drop_table("tema")
    op.drop_table("proposicao")
    op.drop_table("partido")
    op.drop_table("parlamentar")
    op.drop_table("legislatura")
    op.drop_index("ix_coleta_execucao_status_heartbeat", table_name="coleta_execucao")
    op.drop_index("ix_coleta_execucao_origem", table_name="coleta_execucao")
    op.drop_index("ix_coleta_execucao_iniciado_em", table_name="coleta_execucao")
    op.drop_table("coleta_execucao")
