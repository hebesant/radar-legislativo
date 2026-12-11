# Dados e coleta — Radar Legislativo

O esquema PostgreSQL aprovado está implementado em SQLAlchemy Core e migrations
Alembic. Os comandos manuais `historico` e `amostra` coletam dados da Câmara com
auditoria HTTP, publicação atômica e retomada explícita. O primeiro usa o recorte
de produção e o segundo carrega dados para desenvolvimento. Consulte o
[guia completo Dokploy](../docs/implantacao-dokploy.md)
e o [detalhamento dos dados](../docs/dados-coleta/implantacao-dokploy.md).

- [Decisões de modelagem e operação](../docs/dados-coleta/decisoes-modelo-e-coleta.md).
- [Modelo JSON](../docs/dados-coleta/Radar_Legislativo_2026-06-21T21_25_04.207Z.json).
- [Definições SQLAlchemy](radar_data/schema.py).
- [Migration inicial](migrations/versions/0001_esquema_inicial.py).

## Preparar o banco local

Requisitos: Python 3.12+, `uv` e PostgreSQL 16. Execute a partir de `data-api`:

```bash
uv sync --locked
export DATABASE_URL='postgresql://USUARIO:SENHA@localhost:5432/radar_db'
uv run --locked alembic upgrade head
uv run --locked alembic current
uv run --locked alembic check
```

Substitua os dados da conexão pelo ambiente escolhido. Para o PostgreSQL do
Compose local, o host visto pelo terminal é `localhost`; dentro da rede Docker,
é o nome do serviço `postgres`. Não publique credenciais reais no repositório.
Nenhuma URL é carregada automaticamente do `.env` da raiz: o destino deve ser
informado explicitamente. URLs `postgres://` e `postgresql://` usam o driver
`psycopg` instalado no módulo. SQLite não é suportado neste esquema.

A migration `0001` cria as 19 tabelas, 165 colunas, 27 FKs, índices e restrições
aprovados. O Alembic usa a tabela técnica `radar_alembic_version`, adicional às
19 tabelas do domínio/controle. As conexões criadas pelo módulo usam UTC.

As migrations Alembic isoladas não criam usuários PostgreSQL nem concedem permissões.
O módulo `radar_data.deployment` possui comandos explícitos para provisionar
contas e aplicar migrations com grants na implantação dedicada. Use uma
conta apropriada à implantação, conforme a divisão de responsabilidades aprovada.
Não iniciar o coletor com a conta privilegiada de migrations.

## Carregar o recorte de produção

Depois das migrations, execute com a conta do coletor:

```bash
uv run --locked python main.py historico
```

O padrão inclui as legislaturas 55, 56 e 57. Busca parlamentares e seus históricos,
descobre PL, PLP, PEC e MPV por apresentação e por atividade, e busca votações
de todos os órgãos e seus votos. A coleta inclui proposições dos tipos escolhidos
encontradas nos objetos ou efeitos das votações. Proposições relacionadas e de
outros tipos recebem os detalhes necessários para preservar os vínculos com a
fonte. Partidos e temas são preenchidos conforme as referências encontradas.

A descoberta usa janelas mensais delimitadas pelas legislaturas e pela data de
corte em Brasília. É possível carregar uma faixa menor. Os filtros de datas
limitam as buscas de proposições e votações. A listagem de parlamentares continua
por legislatura e os detalhes podem conter registros de fora da janela, conforme
os vínculos da fonte.

```bash
uv run --locked python main.py historico --legislaturas 57 --inicio 2024-06-01 --fim 2024-06-30
```

Uma rodada faz uma requisição por vez, com intervalo de pelo menos um segundo,
até 5.000 tentativas, duas horas ou 10.000 alvos distintos por padrão. O resultado
JSON informa `execucao_id`, `status`, `itens` e `sucessos`. A carga inicial pode
exigir várias rodadas. Após uma interrupção ou correção de uma falha, retome pelo
ID da rodada mais recente para manter a mesma data de corte e continuar pelos
itens pendentes. Cada item incompleto volta a partir da primeira página.

```bash
uv run --locked python main.py historico --retomar ID_DA_EXECUCAO
```

`sucesso` indica que a descoberta e a publicação terminaram para o recorte
registrado e os resultados disponíveis na fonte. A API pode omitir registros
históricos, mesmo quando todas as páginas são percorridas. Para atualizar uma
faixa já carregada, inicie uma nova execução com as datas desejadas. A execução
é manual no contêiner `coletor` pelo comando `python -m radar_data.deployment historico`.

## Coletar a primeira amostra

Depois de aplicar as migrations, usando uma conta com as permissões necessárias:

```bash
uv run --locked python main.py amostra
```

O comando busca os cadastros das legislaturas 55, 56 e 57, as proposições
`535373` e `2344938` e a votação `2344938-60`, com dependências reais necessárias
às FKs. Essa seleção serve para desenvolver consultas e telas; não representa
cobertura completa dessas legislaturas nem dos quatro tipos principais.

Para cada proposição principal, obtém detalhe, autores, temas, tramitações e
relacionadas. Proposições relacionadas e objetos/afetadas de votação recebem
seus detalhes, sem expandir recursivamente todos os seus sub-recursos. Deputados
recebem o cadastro detalhado; autores e últimos relatores também recebem o
histórico. Não busca o histórico de todos os votantes automaticamente.

São realizadas chamadas sequenciais, espaçadas em pelo menos um segundo. A
votação possui centenas de votos e pode exigir várias centenas de requisições
para completar os cadastros, levando vários minutos. A saída final é JSON com
`execucao_id`, `status`, `itens` e `sucessos`; os logs de progresso vão para stderr.

Para limitar uma execução de desenvolvimento:

```bash
uv run --locked python main.py amostra --max-requisicoes 500 --max-segundos 1800
```

O limite conta cada chamada HTTP, incluindo páginas e repetições. Conjunto
incompleto não é publicado, mas itens anteriores já confirmados permanecem.
O retorno do processo é `0` para sucesso, `1` para execução parcial/interrompida,
`2` para erro de configuração/banco ou lock ocupado e `130` para interrupção
manual. Uma resposta HTTP 200 não determina sucesso do item.

Para retomar uma execução identificada nos logs:

```bash
uv run --locked python main.py amostra --retomar 12
```

Substitua `12` pelo ID real. A retomada cria outra execução e outros itens,
ligados aos anteriores, e repete somente os itens não concluídos. Preserva o
escopo lógico original e permite ajustar os orçamentos pelos argumentos do
comando. Não mistura páginas antigas com novas. Execuções deixadas abertas por
uma queda são encerradas como interrompidas depois de confirmar a ausência de
proprietário pelo lock global da amostra.

Esse modo usa exclusão global conservadora para todas as suas escritas, em uma
conexão PostgreSQL dedicada. Não tente utilizá-lo através de um pooler em modo
transacional. Heartbeat usa outra conexão e não concede propriedade por prazo.
Se a sessão proprietária se perder, não publica os dados por outra conexão.

Os campos de data/hora originais são preservados. Somente offsets explícitos
válidos são convertidos para UTC; horários sem fuso continuam com instante nulo.
As respostas textuais são preservadas em `coleta_requisicao`, inclusive erros e
tentativas descartadas. A versão executada é uma assinatura do código do módulo
e do lockfile, registrada em `versao_coletor`.

Repetir o comando não duplica entidades nem associações. Votos e histórico
reconciliam `ativo`, preservando versões e ocorrências sem identificação completa.
Se um conjunto antes não vazio vier vazio, a amostra exige revisão e preserva os
dados anteriores. Remoções em associações sem `ativo` ou tramitações também são
sinalizadas para revisão: não há exclusão física automática. Isso é uma proteção
deliberada da primeira versão, não suporte completo a todas as correções da fonte.

### Execução manual pelo Docker Compose local

O serviço `data-api` está no perfil `coleta` e não possui reinício automático.
O `docker compose up -d` padrão inicia somente a infraestrutura de desenvolvimento.
Para construir a imagem e aplicar as migrations explicitamente:

```bash
docker compose --profile coleta build data-api
docker compose --profile coleta run --rm data-api uv run --frozen alembic upgrade head
docker compose --profile coleta run --rm data-api
```

O último comando usa `amostra` como comando padrão da imagem. Ele utiliza o
`DATABASE_URL` configurado no Compose; verifique o destino antes de executar.
O ambiente Python da imagem fica em `/opt/venv`, fora do volume de código, e
`.dockerignore` impede copiar a `.venv` local para dentro da imagem. Esses ajustes
são para execução manual; nenhum agendamento ou implantação Dokploy foi criado.

## Consultar pelo SQLAlchemy

```python
import sqlalchemy as sa

from radar_data.database import create_database_engine
from radar_data.schema import proposicao

engine = create_database_engine()
with engine.connect() as connection:
    consulta = sa.select(proposicao).order_by(proposicao.c.id).limit(10)
    for registro in connection.execute(consulta).mappings():
        print(registro["id"], registro["sigla_tipo"], registro["ementa"])
engine.dispose()
```

Não há chamadas a `metadata.create_all()` na inicialização. O JSON não é lido em
tempo de execução: alterações futuras devem atualizar os modelos, receber uma
migration revisada e manter o diagrama e a documentação coerentes.

## Evoluir o esquema sem administrar tabelas do Django

```bash
uv run --locked alembic revision --autogenerate -m 'descricao da alteracao'
uv run --locked alembic upgrade head
uv run --locked alembic check
```

Revise a migration antes de aplicá-la. A introspecção automática se limita aos
nomes de tabelas presentes em `radar_data.schema.metadata`, no schema padrão da
conexão. Tabelas Django e outras tabelas desconhecidas são ignoradas. Uma remoção
ou renomeação deliberada precisa de migration explícita, pois o nome antigo
deixará de fazer parte dessa lista. Não importar os modelos atuais dentro de uma
migration antiga: cada revisão deve continuar reproduzível por si só.

`alembic check` não detecta todas as alterações possíveis, especialmente mudanças
em expressões de `CHECK`. As restrições precisam de revisão e testes próprios.
Os modos de coleta compartilham estados, propriedade, retomada e vínculos de
auditoria. FKs simples não garantem todas as invariantes cruzadas; o SQLAlchemy
Core continua permitindo SQL direto.

Para inspecionar o SQL sem conectar ao banco:

```bash
uv run --locked alembic upgrade head --sql > /tmp/radar-esquema.sql
```

O comando ainda exige uma `DATABASE_URL` PostgreSQL válida para identificar o
dialeto, mas não estabelece conexão no modo `--sql`.

## Testes

Testes de configuração, sem banco:

```bash
uv run --locked python -m unittest discover -s tests -v
```

Os testes PostgreSQL são pulados sem `RADAR_TEST_DATABASE_URL`. Para executá-los,
use **um banco exclusivo e descartável** com nome iniciado por
`radar_schema_test`. Os testes de implantação criam e removem um banco adicional
com sufixo `_roles` e quatro contas fixas em um **cluster PostgreSQL exclusivo de
testes**, exigindo uma conta administrativa. Não use um cluster compartilhado.
Os testes do coletor executam `TRUNCATE` nas tabelas de dados
entre casos. O teste de ciclo de migrations remove e recria essas tabelas,
preservando uma tabela externa criada pelo próprio teste.

```bash
export RADAR_TEST_DATABASE_URL='postgresql://USUARIO:SENHA@localhost:55433/radar_schema_test'
uv run --locked python -m unittest discover -s tests -v
```

A variável de testes é independente de `DATABASE_URL`. Nunca use o banco do
grupo ou da VPS nesse comando. A validação inicial foi executada em PostgreSQL
16 isolado, com dados temporários. Cobre contrato de colunas/índices, identidades,
unicidade, FKs `RESTRICT`, valores nulos, ano zero, UTC, JSONB, restrições de coleta
e ciclo upgrade/downgrade sem administrar uma tabela externa. A suíte do esquema
e do coletor possui 26 testes; há mais nove testes de configuração e permissões
de implantação (35 no total). A suíte também cobre idempotência, rollback, auditoria,
paginação, tentativas HTTP, limites, retomada e bloqueio concorrente.

Se uma `.venv` criada pelo contêiner estiver incompatível com o Python local,
use um ambiente separado, sem apagar o ambiente compartilhado:

```bash
export UV_PROJECT_ENVIRONMENT=/tmp/radar-data-venv
uv sync --locked
```

## Próximo passo

Aplicar na VPS a [configuração preparada](../docs/implantacao-dokploy.md),
validar rede e permissões e executar o recorte histórico aprovado. A carga de
validação usa um banco temporário.
Backups, retenção e monitoramento detalhados permanecem adiados, conforme 8.3.
