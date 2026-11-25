# Backend — API do Radar Legislativo

API REST **somente leitura** em Django + Django REST Framework sobre os dados
abertos da Câmara coletados pelo módulo [`data-api`](../data-api/README.md).

| Responsabilidade | Dono |
|---|---|
| Tabelas legislativas (`partido`, `parlamentar`, `proposicao`, `votacao`, `voto`…) | `data-api`, via Alembic |
| Tabelas da aplicação (`auth_*`, `django_*`) | Django, via `migrate` |

O app `legislativo` mapeia as tabelas da Câmara com models `managed = False` e
**não possui pasta de migrations**: o Django nunca cria, altera ou remove essas
tabelas. As tabelas operacionais `coleta_*` não são expostas.

## Estrutura

```
backend/
├── core/          # settings, urls, permissões, paginação, formato de erros, health check
├── contas/        # autenticação JWT sobre os usuários do Django
├── legislativo/   # models não gerenciados, filtros, serializers e endpoints
└── tests/         # pytest (API, autenticação e contrato com o esquema do data-api)
```

## Variáveis de ambiente

| Variável | Padrão | Uso |
|---|---|---|
| `DATABASE_URL` | **obrigatória** | `postgresql://usuario:senha@host:5432/radar_db`. Sem fallback para SQLite |
| `DJANGO_DEBUG` | `true` | Use `false` fora do desenvolvimento |
| `DJANGO_SECRET_KEY` | chave de dev | Obrigatória quando `DJANGO_DEBUG=false` |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1,0.0.0.0` | Lista separada por vírgulas |
| `CORS_ALLOWED_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Origens do frontend |
| `API_LEITURA_PUBLICA` | `false` | `true` libera a leitura dos dados sem login |
| `JWT_ACCESS_MINUTOS` / `JWT_REFRESH_DIAS` | `30` / `1` | Validade dos tokens |

## Rodar localmente

Pré-requisito: PostgreSQL com o esquema do `data-api` aplicado
(`uv run --locked alembic upgrade head` em `data-api/`) e, de preferência, a
amostra coletada (`python main.py amostra`).

```bash
cd backend
uv sync --locked
export DATABASE_URL='postgresql://USUARIO:SENHA@localhost:5432/radar_db'
uv run --locked python manage.py migrate          # só tabelas do Django
uv run --locked python manage.py createsuperuser  # usuário para login na API
uv run --locked python manage.py runserver
```

No PowerShell, troque `export X='...'` por `$env:X = '...'`.

Pelo Docker Compose da raiz, o serviço `backend` já sobe em
<http://localhost:8000>; rode `migrate`/`createsuperuser` com
`docker compose exec backend uv run python manage.py <comando>`.

## Documentação OpenAPI

| URL | Conteúdo |
|---|---|
| <http://localhost:8000/api/docs/> | Swagger UI (use **Authorize** com `Bearer <access>`) |
| <http://localhost:8000/api/redoc/> | ReDoc |
| <http://localhost:8000/api/schema/> | Esquema OpenAPI 3 (YAML; JSON com `?format=json`) |

Para gerar o arquivo e validar: `uv run --locked python manage.py spectacular --validate --file schema.yaml`.

## Autenticação

```bash
# 1. Obter tokens
curl -X POST http://localhost:8000/api/auth/token/ \
     -H 'Content-Type: application/json' \
     -d '{"username": "admin", "password": "sua-senha"}'
# → {"refresh": "...", "access": "..."}

# 2. Consultar com o token de acesso
curl http://localhost:8000/api/proposicoes/ -H 'Authorization: Bearer <access>'

# 3. Renovar o acesso
curl -X POST http://localhost:8000/api/auth/token/renovar/ \
     -H 'Content-Type: application/json' -d '{"refresh": "<refresh>"}'
```

`GET /api/auth/eu/` devolve o usuário autenticado. Não há cadastro público de
usuários: crie-os pelo `createsuperuser` ou pelo `/admin/`.

## Endpoints

Todos são `GET`; qualquer outro método responde `405`. Listas são paginadas com
`?pagina=N&itens=M` (máximo 100) e aceitam `?ordering=campo` (prefixo `-` para
ordem decrescente).

| Rota | Filtros |
|---|---|
| `/api/saude/` | — (pública, verifica o banco) |
| `/api/estatisticas/` | — (totais da base; sem paginação) |
| `/api/proposicoes/tipos/` | — (siglas presentes na base com total; sem paginação) |
| `/api/legislaturas/`, `/{id}/` | — |
| `/api/partidos/`, `/{id}/` | — |
| `/api/temas/`, `/{cod}/` | — |
| `/api/parlamentares/`, `/{id}/` | `nome`, `legislatura`, `sigla_partido`, `sigla_uf` |
| `/api/parlamentares/{id}/historico/` | — |
| `/api/parlamentares/{id}/votos/` | `tipo_voto`, `sigla_partido`, `sigla_uf` |
| `/api/parlamentares/{id}/proposicoes/` | mesmos de proposições |
| `/api/proposicoes/`, `/{id}/` | `sigla_tipo` (ex.: `PL,PEC`), `ano`, `numero`, `cod_situacao`, `tema`, `autor`, `q` |
| `/api/proposicoes/{id}/tramitacoes/` | — |
| `/api/proposicoes/{id}/relacionadas/` | — |
| `/api/proposicoes/{id}/votacoes/` | — |
| `/api/votacoes/`, `/{id}/` | `data_inicio`, `data_fim`, `sigla_orgao`, `aprovacao`, `proposicao` |
| `/api/votacoes/{id}/votos/` | `tipo_voto`, `sigla_partido`, `sigla_uf` |

### Regras do contrato de dados respeitadas pela API

- Histórico parlamentar e votos retornam apenas registros correntes (`ativo = true`).
- Campos `*_original` trazem o texto recebido da Câmara; o instante UTC
  correspondente é `null` quando o fuso não foi confirmado.
- `ano = 0` é devolvido como recebido.
- `?ordering=data_apresentacao` (proposições) e `?ordering=data_hora`
  (tramitações) ordenam pelo texto original, pois o instante UTC costuma ser
  nulo (a Câmara não informa o fuso). O front exibe o original nesse caso.
- `aprovacao: null` não é rejeição; `?aprovacao=false` não inclui votações nulas.
- Votação: `objetos_possiveis` (candidatos) e `proposicoes_afetadas` são listas
  distintas; nenhuma proposição é apresentada como objeto confirmado.
- Filtros `sigla_partido`/`sigla_uf` de parlamentares usam eventos correntes do
  histórico; não indicam partido atual nem período de filiação.
- Relacionadas seguem a direção consultada na Câmara, sem associação inversa.

### Formato de erro

```json
{"erro": {"status": 400, "codigo": "requisicao_invalida",
          "mensagem": "Parâmetros inválidos.", "detalhes": {"ano": ["Informe um número."]}}}
```

Códigos: `requisicao_invalida` (400), `nao_autenticado` (401), `acesso_negado`
(403), `nao_encontrado` (404), `metodo_nao_permitido` (405),
`banco_indisponivel` (503), `erro_interno` (500).

## Testes

```bash
cd backend
uv run --locked pytest
```

Sem configuração extra, os testes usam SQLite em memória e criam as tabelas
legislativas a partir dos models apenas durante a sessão de testes. A
`DATABASE_URL` do ambiente é ignorada pelos testes. Para rodar em PostgreSQL,
use **um banco descartável**:

```bash
export RADAR_TEST_DATABASE_URL='postgresql://USUARIO:SENHA@localhost:5432/radar_api_test'
uv run --locked pytest
```

`tests/test_contrato_esquema.py` compara colunas e nulidade de cada model com o
modelo JSON aprovado em `docs/dados-coleta/`. Se o `data-api` alterar o esquema,
esse teste aponta o que precisa ser atualizado em `legislativo/models.py`. Ele é
pulado quando `docs/` não está disponível (por exemplo, dentro do contêiner).

## Cuidados

- Não rode `makemigrations legislativo`: o app não deve ter migrations.
- Mudanças nas tabelas legislativas são feitas no `data-api` (Alembic) e depois
  refletidas em `legislativo/models.py`.
- `managed = False` não impede escrita pelo ORM; em produção, a conta do banco
  usada pela API deve ter apenas leitura nas tabelas legislativas (ponto 8.2 do
  [registro de decisões](../docs/dados-coleta/decisoes-modelo-e-coleta.md)).


## Implantação no Dokploy

A imagem de produção usa `Dockerfile.production`, Gunicorn e WhiteNoise; o
Dockerfile original permanece para desenvolvimento. O Compose de implantação
configura `core.settings_production`, DEBUG desligado, HTTPS/cookies seguros e
segredos em runtime. Consulte o [guia de implantação](../docs/implantacao-dokploy.md).

As tabelas Django ficam no schema `radar_app`, com migration pela conta
`radar_django_migracao`. A conta `radar_api` pode escrever nesse schema e somente
consultar o domínio legislativo no `public`, sem ler a auditoria. O serviço
manual `migrar-backend` aplica migrations; o startup do servidor não as executa.
