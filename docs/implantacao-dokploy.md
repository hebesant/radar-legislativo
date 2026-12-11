# Implantação do Radar Legislativo no Dokploy

O arquivo de implantação é [`compose.dokploy.yml`](../compose.dokploy.yml).
Ele inclui PostgreSQL, coletor, backend Django e frontend React. Não usar o
`docker-compose.yml`, destinado ao desenvolvimento local.

## Endereços e fluxo

| Endereço | Uso |
|---|---|
| `https://radarlegislativo.app.br` | Site do Radar |
| `https://radarlegislativo.app.br/api/` | API Django pelo mesmo domínio |
| `https://radarlegislativo.app.br/admin/` | Administração Django |
| `painel.fluxushub.com.br` | Reservado para o painel Dokploy, configuração separada |

O Traefik do Dokploy encaminha o domínio do site ao serviço `frontend`, porta
interna **8080**. O Nginx serve o build do React, permite abrir rotas da SPA
diretamente e encaminha `/api`, `/admin` e `/static` ao `backend:8000`. O browser
usa `/api` no próprio endereço: não recebe o nome interno `backend`, credenciais
de banco ou URL localhost de desenvolvimento. Cookies e CSRF seguem a mesma origem.

O backend usa Gunicorn com dois workers e duas threads por worker; WhiteNoise
serve o resultado do `collectstatic` gerado na construção da imagem. As imagens
web executam sem root, sem capabilities, com filesystem somente leitura e `/tmp`
volátil. Os Dockerfiles de desenvolvimento foram mantidos separados.

Nenhum serviço publica portas no host. O frontend compartilha apenas a rede
`web` com o backend; PostgreSQL e coletor ficam na rede `dados`. No Dokploy, a
rede do Traefik deve ser adicionada **somente ao frontend**, pelo recurso Domains.
Conferir o Preview Compose: a rede `web` entre frontend/backend e a rede `dados`
devem permanecer. Não montar o socket Docker nem publicar 5432/8000/8080/5173.

## Configurar GitHub e Environment

1. Enviar ao GitHub o commit com esta versão. Selecionar o repositório/branch
   corretos no serviço **Docker Compose** do Dokploy, não em modo Stack.
2. Usar o caminho **`./compose.dokploy.yml`**, com checkout completo do monorepo.
3. Preencher Environment conforme [`deploy/dados/.env.example`](../deploy/dados/.env.example):

```dotenv
RADAR_DB_ADMIN_PASSWORD=
RADAR_DB_MIGRATION_PASSWORD=
RADAR_DB_COLLECTOR_PASSWORD=
RADAR_DB_API_PASSWORD=
RADAR_DB_DJANGO_MIGRATION_PASSWORD=
DJANGO_SECRET_KEY=
DJANGO_ALLOWED_HOSTS=radarlegislativo.app.br
DJANGO_CSRF_TRUSTED_ORIGINS=https://radarlegislativo.app.br
API_LEITURA_PUBLICA=true
```

Gerar **seis valores aleatórios diferentes**, um para cada senha/chave, com
`openssl rand -hex 32`. As cinco senhas PostgreSQL precisam ter pelo menos 24
caracteres; a chave Django exige pelo menos 50. Não copiar os valores de teste
ou de desenvolvimento. Manter `.env` gerado pelo Dokploy habilitado. Segredos não
são argumentos de build e não entram no build do frontend.

A variável nova `RADAR_DB_DJANGO_MIGRATION_PASSWORD` também é necessária quando
o banco já foi iniciado pela versão anterior de dados. Manter as senhas antigas
que ainda forem válidas e gerar somente os segredos novos. Alterar uma variável
não troca automaticamente a senha administrativa de um volume PostgreSQL já
inicializado; não apagar o volume para corrigir credenciais.

Manter Auto Deploy desligado durante a preparação. Nunca remover ou renomear o
volume/projeto de dados ao acrescentar backend/frontend. O nome do projeto
Compose deve continuar o mesmo da implantação anterior para reutilizar o volume.

## Primeira implantação e migrations

O deploy inicia os serviços, mas não aplica migrations nem faz coleta. Até
provisionar as contas, o healthcheck do backend poderá estar indisponível. Isso
não deve ser corrigido usando a conta administrativa no backend. Manter o site
sem acesso público até terminar a preparação e verificar as rotas.

Na VPS, entrar no checkout e utilizar **o nome efetivo do projeto Compose** do
Dokploy, conforme o [guia de dados](dados-coleta/implantacao-dokploy.md). Executar
na ordem, usando o `.env` gerado pelo painel:

```bash
cd /CAMINHO_DO_CHECKOUT_GERENCIADO_PELO_DOKPLOY

docker compose -p NOME_COMPOSE_DO_DOKPLOY -f compose.dokploy.yml run --rm --build preparar
docker compose -p NOME_COMPOSE_DO_DOKPLOY -f compose.dokploy.yml run --rm --build migrar
docker compose -p NOME_COMPOSE_DO_DOKPLOY -f compose.dokploy.yml run --rm --build migrar-backend
```

Não usar `up --profile administracao`: as operações manuais precisam dessa ordem.
O provisionamento pode ser reaplicado para acrescentar a nova conta/schema sem
apagar os dados. A migration Alembic reaplica as permissões de leitura da API.
A migration Django só cria/altera suas tabelas na área `radar_app`; o comando
`migrar_implantacao` protege ao final o histórico `django_migrations` contra
escrita da API. O provisionamento preserva essa proteção ao ser reaplicado.

No terminal do contêiner `coletor`, verificar e iniciar a carga histórica de produção:

```bash
/opt/venv/bin/python -m radar_data.deployment verificar
/opt/venv/bin/python -m radar_data.deployment historico
```

A carga padrão cobre as legislaturas 55 a 57 até a data de corte, com PL, PLP,
PEC, MPV e votações de todos os órgãos. Se o resultado indicar interrupção por
orçamento, retomar com `historico --retomar ID_DA_EXECUCAO`, usando o ID mais
recente. O [guia do coletor](../data-api/README.md#carregar-o-recorte-de-produção)
descreve como ajustar o recorte e consultar os resultados.

No terminal do contêiner **backend**, criar o administrador Django:

```bash
/opt/venv/bin/python manage.py createsuperuser
/opt/venv/bin/python manage.py check --deploy
```

A conta Django é independente do administrador do Dokploy. Não há cadastro
público de usuários na API. Não compartilhar as credenciais administrativas.
O HSTS permanece desabilitado inicialmente, gerando o aviso correspondente
no `check --deploy`; configurar HSTS após confirmar DNS/HTTPS, sem aplicar a
política a subdomínios ainda não preparados. E-mails também permanecem
explicitamente desabilitados (`MAILERS={}`), gerando `mail.W001`. Não existe
fluxo de envio nesta versão; configurar e testar um mailer real antes de
habilitar notificações ou recuperação por e-mail. Nenhuma mensagem é impressa
com conteúdo sensível nos logs de produção.

## Separação de permissões

| Conta | Escopo |
|---|---|
| `radar_admin` | Administração PostgreSQL dedicada; usada só para provisionar |
| `radar_migracao` | Proprietária dos objetos legislativos/operacionais no `public` |
| `radar_coletor` | Leitura/inserção/atualização dos dados coletados, sem DDL/exclusão |
| `radar_django_migracao` | Proprietária do schema `radar_app` e das migrations Django |
| `radar_api` | Somente leitura das 15 tabelas legislativas e leitura/escrita das tabelas próprias em `radar_app` |

A API não lê as quatro tabelas de auditoria e não altera dados legislativos. O
Django usa `search_path=radar_app,public`: suas tabelas são criadas no primeiro
schema; os models legislativos não gerenciados consultam as tabelas no segundo.
O coletor não acessa as tabelas de usuários/sessões. Não há associação entre
contas de execução e contas proprietárias. Privilégios padrão de escrita da API
são limitados às tabelas/sequências criadas pela conta Django no schema `radar_app`.

Em produção, usar sempre `migrar-backend` para migrations Django. O histórico
`radar_app.django_migrations` permanece somente leitura para o runtime. Rodar `migrate`
com a conta de runtime deve falhar por falta de DDL; essa proteção é intencional.
Alterações futuras nas tabelas legislativas continuam sendo feitas pelo Alembic,
com atualização coordenada dos models Django. Não usar `makemigrations legislativo`.

## Publicar o domínio

Após a preparação:

1. Criar um registro DNS **A** de `radarlegislativo.app.br` para o IPv4 atual da VPS.
   Criar AAAA apenas se IPv6 estiver configurado e testado.
2. No serviço Compose, abrir **Domains → Add Domain** e selecionar:
   - Host: `radarlegislativo.app.br`.
   - Serviço: **frontend**.
   - Porta do contêiner: **8080**.
   - Caminho: `/`, sem remoção de prefixo.
   - HTTPS habilitado, certificado Let's Encrypt e redirecionamento HTTP→HTTPS.
3. Atualizar `DJANGO_ALLOWED_HOSTS` e `DJANGO_CSRF_TRUSTED_ORIGINS` no **Environment**
   com os valores da seção de configuração, pois o painel sobrescreve os padrões do Compose.
4. Conferir o Preview Compose. Antes da emissão do certificado, liberar entrada
   TCP **80 e 443** no firewall da Hetzner. Manter SSH restrito e **3000 fechada ao público**.
5. Implantar a configuração de domínio e conferir a emissão do certificado HTTPS.
6. Testar `/`, abertura direta de `/parlamentares`, `/api/saude/`,
   `/api/proposicoes/`, `/admin/login/` e o CSS do admin.

O backend confia no cabeçalho de protocolo recebido pelo proxy privado. Não
publicar o backend diretamente nem expor Nginx fora do Traefik em produção. O
Django redireciona requisições HTTP de API/admin para HTTPS e usa cookies seguros.
O frontend usa o mesmo domínio, sem necessidade de liberar CORS de outras origens.

A configuração de **painel.fluxushub.com.br** é feita nas configurações da
instância Dokploy, não como domínio destes serviços. Manter o túnel atual até
configurar e verificar HTTPS e as restrições de acesso do painel. Não abrir 3000
para publicar o domínio do site ou do painel.

## Atualizações e verificação

O build do frontend é reproduzível com `npm ci`; o lockfile foi sincronizado com
as dependências já declaradas. As dependências Python usam o `uv.lock` atualizado.
Não há hot reload, bind mounts de código ou execução de servidores de desenvolvimento
no Compose de implantação. Os limites de memória atuais somam aproximadamente
2,1 GiB nos quatro serviços permanentes, além do consumo do Dokploy/builds;
construir sequencialmente na VPS de 4 GB e observar memória/disco.

A validação passou em contêineres locais descartáveis: 57 testes do backend e
35 testes de dados/permissões, construção das imagens, migrations com contas
separadas e testes HTTP de SPA, assets, frontend→API, paginação, 404 JSON, admin,
estáticos, redirecionamento HTTPS e autenticação JWT. O envio de e-mail e HSTS
continuam com os avisos explicitados acima; não foram silenciados.
A verificação remota de DNS, certificado, rede e portas continua necessária. Não
há deploy remoto automático nem credenciais reais nestes arquivos. Backups,
retenção e monitoramento detalhados permanecem adiados conforme a decisão 8.3.

Referências: [domínios Compose no Dokploy](https://docs.dokploy.com/docs/core/docker-compose/domains),
[implantação Django](https://docs.djangoproject.com/en/6.0/howto/deployment/checklist/),
[WhiteNoise](https://whitenoise.readthedocs.io/en/stable/django.html).
