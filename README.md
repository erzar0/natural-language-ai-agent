# AI Agent — Python Skeleton

A production-ready Python skeleton project featuring a modern AI + PostgreSQL stack. Configured with Python 3.14, using `uv` as the package manager and `pyrefly` for ultra-fast type checking.

## 🛠️ Technology Stack

- **Core Runtime:** Python 3.14 (stable)
- **Package Management:** `uv` (extremely fast pip replacement and workspace tool)
- **Stateful LLM Orchestration:** `langgraph` (StateGraph workflow engine)
- **Structured LLM Orchestration:** `pydantic-ai` (structured agent outputs)
- **LLM Proxy Service:** `litellm` (async multi-provider endpoint calls)
- **Web UI Portal:** `streamlit` (sidebar-based admin/testing interface)
- **Database Layer:** SQLAlchemy Async (`asyncpg`) + PostgreSQL 17
- **Database Extensions:** `pgvector` (embeddings similarity) + `PostGIS` (geospatial geometry)
- **Database Migrations:** `alembic` (async database schema migrations)
- **Sandbox Code Execution:** `e2b-code-interpreter` (sandboxed code execution runtime)
- **Quality Assurance:** `ruff` (linter & formatter) + `pyrefly` (Meta's Rust-based type checker)
- **Testing:** `pytest` (async testing with `testcontainers` for containerized PostgreSQL)

---

## 📋 Prerequisites

- **WSL 2 / Linux** environment
- **uv** package manager (Install via: `curl -LsSf https://astral.sh/uv/install.sh | sh`)
- **Docker Desktop** (Required to run local PostgreSQL services and integration tests)

---

## 🚀 Quick Start Guide

### 1. Clone and Pinned Version Setup
`uv` will automatically download and configure Python 3.14 as specified in `.python-version`:
```bash
# Sync dependencies and lockfile
uv sync
```

### 2. Configure Environment Variables
Copy the template configuration file:
```bash
cp .env.example .env
```
Fill in the variables in `.env` (such as `OPENAI_API_KEY`, `E2B_API_KEY`, etc.).

### 3. Spin Up PostgreSQL Services
Start the PostgreSQL container with pgvector and PostGIS:
```bash
docker compose up -d
```

### 4. Apply Database Migrations
Initialize and run migrations to create the database schema:
```bash
uv run alembic upgrade head
```

### 5. Launch the Streamlit Portal
Run the admin UI:
```bash
uv run streamlit run src/ai_agent/app.py
```
Open `http://localhost:8501` to access the dashboard.

---

## 📂 Project Structure

```
ai_agent/
├── .streamlit/
│   └── config.toml          # Streamlit UI configurations
├── docker/
│   ├── Dockerfile.postgres  # Custom Postgres + pgvector + PostGIS image
│   └── init.sql             # SQL script enabling database extensions
├── src/
│   └── ai_agent/
│       ├── agents/          # LangGraph stateful and PydanticAI structured agents
│       ├── db/              # SQLAlchemy models, async engines, and migrations
│       ├── services/        # LiteLLM client & E2B sandboxed execution wrappers
│       ├── app.py           # Streamlit Web UI application
│       └── config.py        # Pydantic-Settings environment loading
├── tests/
│   ├── conftest.py          # Pytest shared fixtures (Postgres Testcontainer)
│   ├── test_config.py       # Configuration unit tests
│   └── test_db.py           # Database CRUD & similarity query integration tests
├── pyproject.toml           # Unified dependencies, ruff, and pyrefly settings
├── docker-compose.yml       # PostgreSQL database compose setup
└── .python-version          # Python 3.14 target pin
```

---

## 💻 Development Workflow

### Run Code Formatting & Lint Checks
```bash
uv run ruff check src/ tests/
```

### Run Static Type Checking (pyrefly)
```bash
uv run pyrefly check src/
```

### Run Automated Tests
```bash
# Run all unit tests (skips DB tests if Docker is not running)
uv run pytest -v
```
