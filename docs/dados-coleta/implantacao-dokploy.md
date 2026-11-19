# Implantação inicial dos dados no Dokploy

Este guia detalha a parte de dados. O Compose agora também inclui Django e
frontend: siga primeiro o [guia completo de implantação](../implantacao-dokploy.md),
que contém o domínio, as variáveis novas e a migration Django. Nenhuma operação
é aplicada automaticamente à VPS por estes arquivos.

## Antes de implantar

- Usar o Ubuntu reinstalado após o incidente, atualizado, com SSH por chave.
- Manter o firewall da Hetzner associado à VPS: SSH limitado ao IP atual e
  porta 3000 fechada ao público. Acessar o Dokploy pelo túnel já configurado.
- Não reutilizar senhas anteriores ao incidente. Concluir o teste e a declaração
  solicitados pela Hetzner separadamente; estes arquivos não comprovam a resolução.
- Disponibilizar no GitHub o commit que contém os arquivos abaixo. Configurações
  locais não chegam ao Dokploy antes de commit/push. O repositório deve ser o
  próprio Radar, e a branch/revisão selecionadas precisam ser conferidas.

## Desenho da implantação

Usaremos um serviço **Docker Compose** para o Radar dentro do Dokploy,
com o arquivo [`compose.dokploy.yml`](../../compose.dokploy.yml) da raiz. Selecionar
**Compose**, não **Stack**: usamos build local e perfis de operações manuais.
O Compose de desenvolvimento `docker-compose.yml` continua separado.

Essa opção concretiza a alternativa de banco e coletor administrados por Compose,
em lugar do serviço de banco nativo inicialmente proposto. O PostgreSQL do Radar
fica independente do PostgreSQL interno do Dokploy. Não criar um segundo banco
Radar nativo no painel para esta mesma implantação.

| Serviço | Comportamento |
|---|---|
| `postgres` | Banco persistente, healthcheck e nenhuma porta publicada no host |
| `coletor` | Imagem do módulo de dados, disponível para comandos manuais; fica em espera ao iniciar |
| `preparar` | Perfil `administracao`: provisiona as contas e restringe privilégios |
| `migrar` | Perfil `administracao`: aplica Alembic e as permissões por tabela |
| `backend` / `frontend` | Django/Gunicorn e React/Nginx, configurados no guia completo |
| `migrar-backend` | Perfil `administracao`: migrations Django no schema radar_app |

A rede `dados` é própria deste Compose; não há conexão automática à
`dokploy-network`, nem montagem do socket Docker, código local ou diretório do
checkout. Ela permite a saída necessária para a API da Câmara. Sem `ports`, o
PostgreSQL não é publicado na internet, mas permanece acessível ao administrador
do host e a contêineres autorizados na mesma rede.

O volume `dados_postgres` persiste entre recriações. Seu nome recebe o prefixo do
projeto Compose: **mantenha o mesmo nome de projeto no Dokploy**. Não use
`docker compose down -v`, não remova esse volume e não faça limpeza de volumes
na VPS após iniciar a base. Mudar o nome do projeto pode selecionar outro volume
vazio, sem significar que o anterior foi perdido.

O PostgreSQL tem limite de 768 MiB/1 CPU, até 50 conexões e shared buffers de
128 MiB. Cada contêiner de operação tem limite de 768 MiB/1 CPU, sem reserva
exclusiva de CPU. São valores iniciais para a VPS de 4 GB, compartilhada com o
Dokploy; medir consumo e espaço antes de ampliar o recorte. O coletor executa
como UID/GID 10001, sem capabilities, com filesystem somente leitura e `/tmp`
volátil. Seus logs Docker têm rotação de tamanho; isso não apaga corpos HTTP do
banco nem implementa a política de backups/monitoramento adiada em 8.3.

## Credenciais e permissões

No **Environment** do serviço Compose no Dokploy, cadastrar os cinco nomes de
[`deploy/dados/.env.example`](../../deploy/dados/.env.example). Gerar cada senha
separadamente, por exemplo no computador do administrador:

```bash
openssl rand -hex 32
```

Executar cinco vezes, salvar os valores em um gerenciador de senhas e cadastrar
um valor diferente por variável. Não colocar senhas em commit, comandos com
argumentos literais, tickets ou prints do painel. O módulo exige pelo menos
24 caracteres e recusa senhas iguais no provisionamento.

| Conta | Senha no Dokploy | Uso |
|---|---|---|
| `radar_admin` | `RADAR_DB_ADMIN_PASSWORD` | Administração do cluster dedicado e provisionamento; não usar na aplicação |
| `radar_migracao` | `RADAR_DB_MIGRATION_PASSWORD` | Proprietária dos objetos Alembic, com CREATE no schema public; sem superuser/CREATEDB/CREATEROLE |
| `radar_coletor` | `RADAR_DB_COLLECTOR_PASSWORD` | SELECT/INSERT/UPDATE nas 19 tabelas e USAGE/SELECT nas sequências; somente SELECT na revisão Alembic |
| `radar_api` | `RADAR_DB_API_PASSWORD` | SELECT nas 15 tabelas do domínio e escrita nas tabelas da aplicação em radar_app; sem auditoria/DDL |
| `radar_django_migracao` | `RADAR_DB_DJANGO_MIGRATION_PASSWORD` | Proprietária do schema radar_app; sem DDL nos objetos Alembic |

O contêiner persistente `coletor` recebe somente sua própria senha. As contas
de migrations ficam nos serviços manuais; o backend recebe apenas a credencial
da API, e `postgres` recebe a administrativa. Um administrador do host/Dokploy pode inspecionar a configuração
Docker; essa separação limita o que cada aplicação recebe, não restringe o
administrador da plataforma.

O coletor não tem DELETE/TRUNCATE/DDL. A API não tem escrita nos dados
legislativos; pode alterar/excluir registros da aplicação em radar_app. Nenhuma
conta de execução pode administrar contas ou assumir o papel de migrations. O provisionamento revoga os privilégios
públicos de conexão, temporários e criação no banco/schema dedicado. Por isso
não deve ser executado em um banco compartilhado com outros projetos.

O provisionamento não toma posse de tabelas existentes. Recusa contas homônimas
sem o marcador desta implantação e associações inesperadas a outros papéis.
A migration concede acesso pela lista explícita de tabelas do módulo. Não há
GRANT genérico para todas as tabelas futuras: cada migration deve ser aplicada
pelo comando `migrar` para reaplicar a lista atualizada de permissões. A migration
e suas concessões são confirmadas na mesma transação. Um advisory lock impede
concorrência com outra migration/provisionamento e com uma coleta em andamento.

As contas e o schema Django foram acrescentados na ampliação da implantação.
**`radar_api` permanece leitura do domínio e recebe escrita somente em radar_app.** Contas individuais
e o encaminhamento do banco em loopback/túnel continuam uma etapa separada;
nenhuma porta PostgreSQL precisa ser aberta ao público para isso.

## Configuração no Dokploy

1. Criar projeto `Radar Legislativo`, ambiente de implantação e serviço **Compose**.
2. Conectar a fonte GitHub, selecionar o repositório e a branch desejada.
3. Usar o caminho **`compose.dokploy.yml`**, com checkout completo do monorepo.
4. Cadastrar as cinco senhas, DJANGO_SECRET_KEY e as configurações de domínio no Environment e manter habilitada a criação do
   arquivo `.env` pelo Dokploy. Não cadastrar DATABASE_URL de desenvolvimento.
5. Para os serviços de dados, não configurar domínios/portas e manter Auto Deploy
   desligado durante a preparação. Conectar o GitHub não exige publicar a porta
   3000. Webhooks futuros precisam de uma URL pública HTTPS protegida e acessível
   ao GitHub; o túnel local não é um destino público de webhook. Se a fonte Git
   usar SSH, a regra de saída atual não libera TCP 22: preferir clone HTTPS nesta
   etapa ou revisar explicitamente o destino de saída necessário.
6. Fazer o primeiro deploy manual. PostgreSQL, coletor, backend e frontend iniciam; nenhuma
   migration, criação de contas ou carga é disparada pelo startup.

O deploy deve construir a imagem a partir de `data-api/Dockerfile`. O contêiner
`coletor` fica em `sleep infinity`: é intencional, pois o processo de coleta
termina depois de uma rodada. Reiniciar esse contêiner não repete a coleta.

## Provisionar e migrar explicitamente

Estas duas operações são pontuais e exigem as credenciais que não estão no
contêiner do coletor. Na VPS, use o checkout e o nome de projeto Compose exatos
mostrados pelo Dokploy. Não use um clone separado sem o mesmo projeto/rede/env.

No terminal administrativo da VPS, entre no diretório do checkout que contém
`compose.dokploy.yml` e o `.env` gerado pelo Dokploy. Substitua o nome abaixo pelo
nome **efetivo do projeto Compose** (não apenas o título do projeto na interface):

```bash
cd /CAMINHO_DO_CHECKOUT_GERENCIADO_PELO_DOKPLOY

docker compose -p NOME_COMPOSE_DO_DOKPLOY -f compose.dokploy.yml run --rm --build preparar
docker compose -p NOME_COMPOSE_DO_DOKPLOY -f compose.dokploy.yml run --rm --build migrar
```

Use `sudo docker` se seu usuário não administra Docker diretamente. Não adicione
os colegas ao grupo docker apenas para acesso ao banco.

Para identificar os recursos corretos sem imprimir credenciais, na VPS:

```bash
docker ps --filter label=com.docker.compose.service=postgres \
  --format 'table {{.ID}}\t{{.Label "com.docker.compose.project"}}'
```

Se houver mais de um resultado, identificar o contêiner do Radar no painel antes
de prosseguir. As labels `com.docker.compose.project.working_dir` e
`com.docker.compose.project.config_files` do contêiner indicam diretório e arquivo
usados; conferir esses caminhos com a instalação concreta do Dokploy.

O primeiro comando retorna sucesso quando as contas estão provisionadas; o
segundo aplica `0001` e os grants. Na implantação completa, executar em seguida
`migrar-backend`, conforme o guia principal. Use `run` na ordem indicada; não use
`up` com o perfil `administracao`, que poderia iniciar operações em paralelo. Se houver erro, não iniciar a coleta. O
PostgreSQL oficial só usa POSTGRES_PASSWORD para inicializar um volume vazio:
alterar Environment não troca automaticamente a senha administrativa de um banco
já criado. Rotação de senhas exige operação explícita, teste de conexão e
recriação dos contêineres consumidores; nunca apagar o volume para "corrigir" senha.

## Verificar e executar a primeira amostra

No terminal **do contêiner `coletor`**, aberto pelo Dokploy:

```bash
/opt/venv/bin/python -m radar_data.deployment verificar
```

O resultado esperado é `{"status": "pronto", "revisao": "0001", "tabelas": 19}`.
Depois, ainda no mesmo contêiner:

```bash
/opt/venv/bin/python -m radar_data.deployment coletar
```

Esse comando monta a URL a partir da credencial do coletor, sem imprimir a senha.
Para limitar ou retomar uma rodada:

```bash
/opt/venv/bin/python -m radar_data.deployment coletar --max-requisicoes 100 --max-segundos 600
/opt/venv/bin/python -m radar_data.deployment coletar --retomar ID_DA_EXECUCAO
```

Logs do comando acompanham o terminal onde ele foi iniciado; não presumir que
saída de `docker exec` apareça em `docker compose logs`. Mantenha o terminal aberto
até o resumo final e registre o ID para eventual retomada. O heartbeat e o lock
protegem o domínio; não há recuperação/agendamento automáticos. As respostas
HTTP e os diagnósticos ficam preservados no PostgreSQL.

Conferir o status final e as contagens antes de compartilhar o acesso com o grupo.
A primeira amostra não representa a cobertura histórica completa.

## Atualizações e limites desta preparação

Permanecem manuais: migrations, coleta e autorização para publicar o primeiro
deploy. Rebuild/redeploy da imagem pode interromper uma coleta em andamento;
aguardar seu término e consultar os registros antes de retomar. Atualizações não
devem correr automaticamente no meio de uma rodada. Não executar downgrade como
procedimento normal de atualização.

As imagens Python/uv/PostgreSQL são referências por tag; o lockfile fixa as
dependências Python, mas não torna todo o build imutável por digest. Atualizações
de imagens devem ser construídas e verificadas antes de aplicar à VPS.

Esta preparação foi validada somente em contêineres locais descartáveis. Rede,
portas efetivamente publicadas (IPv4/IPv6), espaço em disco, credenciais, acesso
real do grupo e funcionamento na instalação específica do Dokploy ainda precisam
ser verificados na VPS. Backups, retenção e monitoramento detalhados continuam
adiados conforme 8.3; não foram implantados nem substituídos pelo volume persistente.

Referências: [Compose no Dokploy](https://docs.dokploy.com/docs/core/docker-compose),
[imagem oficial PostgreSQL](https://hub.docker.com/_/postgres),
[privilégios PostgreSQL 16](https://www.postgresql.org/docs/16/ddl-priv.html).
