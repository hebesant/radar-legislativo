# Radar Legislativo

Repositório principal do projeto de TCC "Radar Legislativo". Este monorepo contém o frontend em React/Vite, o backend em Django, a API/Worker de extração de dados e a infraestrutura Docker.

## Pré-requisitos

* [Docker](https://docs.docker.com/get-docker/) e Docker Compose
* [uv](https://github.com/astral-sh/uv) (Gerenciador de pacotes Python de alta performance)
* [Node.js](https://nodejs.org/) (Para gerenciamento local de pacotes do frontend)

## Configuração Inicial (Primeira Vez)

1. **Clone o repositório:**
   ```bash
   git clone <url-do-repositorio>
   cd radar-legislativo
   ```

2. **Configure as Variáveis de Ambiente:**
   Crie uma cópia do arquivo de exemplo na raiz do projeto:
   ```bash
   cp .env.example .env
   ```
   *O arquivo `.env.example` já contém as credenciais padrão de desenvolvimento do banco local.*

3. **Suba a infraestrutura:**
   ```bash
   docker compose up -d --build
   ```
   O Docker fará o download das imagens, criará o banco PostgreSQL na porta 5432 e iniciará os servidores do Django, Vite e Worker em segundo plano.

## 🐍 Backend (Django)

O servidor local já estará rodando via Docker. Para executar tarefas administrativas no seu terminal apontando para o banco de dados do container, utilize o `uv` injetando a string de conexão.

1. **Acesse o diretório:**
   ```bash
   cd backend
   ```

2. **Aplicações de Migrations:**
   ```bash
   env DATABASE_URL="postgresql://radar_admin:radar_senha_dev@localhost:5432/radar_db" uv run python manage.py migrate
   ```

3. **Criar Superusuário (Admin):**
   ```bash
   env DATABASE_URL="postgresql://radar_admin:radar_senha_dev@localhost:5432/radar_db" uv run python manage.py createsuperuser
   ```

* **API Local:** [http://localhost:8000](http://localhost:8000)
* **Painel Admin:** [http://localhost:8000/admin](http://localhost:8000/admin)

## ⚛️ Frontend (React / Vite)

O servidor Vite reflete as alterações de código instantaneamente via container. Você só precisa instalar as dependências localmente para o seu editor de código (VS Code) reconhecer os pacotes e a tipagem.

1. **Acesse o diretório:**
   ```bash
   cd frontend
   ```

2. **Instale os pacotes locais:**
   ```bash
   npm install
   ```

* **Aplicação Local:** [http://localhost:5173](http://localhost:5173)

## ⚙️ Data-API (Worker)

Módulo responsável pela comunicação com a API da Câmara dos Deputados e extração de dados. O worker roda em um loop contínuo em segundo plano gerenciado pelo Docker.

* **Visualizar logs de extração:**
  ```bash
  docker logs -f radar_worker
  ```

## 🐳 Comandos Úteis do Docker (Rodar na raiz do projeto)

* **Iniciar os serviços:** `docker compose up -d`
* **Parar os serviços:** `docker compose down`
* **Reconstruir imagens (após instalar novas bibliotecas):** `docker compose up -d --build`
* **Parar e destruir o banco de dados (Reset completo):** `docker compose down -v`
