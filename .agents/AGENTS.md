# Project Rules and Guidelines — AI Agent Workspace

This document defines coding styles, dependency rules, and architectural boundaries for agents developing in this repository.

---

## 🛠️ Tooling & Environment
- **Python Version:** Always target Python `3.14`.
- **Package Manager:** Use `uv` exclusively for dependency management (`uv sync`, `uv run`, `uv add`). Do not use raw pip or poetry.
- **Linters:** Use Ruff (`uv run ruff check src/ tests/`). Always resolve lint warnings or use precise noqa suppresses for deliberate patterns (e.g., side-effect imports).
- **Type Checking:** Use Pyrefly (`uv run pyrefly check src/`). Make sure all type constraints are strictly followed, and add `# pyrefly: ignore` for type constraints that Pyrefly's current version cannot fully resolve (e.g., specific E2B container constructor unpacks).

---

## 🤖 AI Agent Guidelines (PydanticAI & LangGraph)
- **PydanticAI v2 API:**
  - Instantiating `Agent` requires passing `output_type` instead of the deprecated `result_type` parameter.
  - `RunContext` uses keyword-only arguments. When mocking or instantiating, pass keyword parameters explicitly (`deps`, `model`, `usage`).
  - Standard tool functions default to `_ctx: RunContext[object]` dependencies type rather than `RunContext[None]` if `deps_type` is not custom-configured on the agent.
- **LangGraph Stateful Graphs:**
  - Use Pydantic `BaseModel` (with `Field`) as the state schema class instead of standard dictionaries or typed dicts to ensure full compatibility with Pyrefly type checking.
  - Use `Annotated[list[AnyMessage], add_messages]` to specify reducer operations inside the Pydantic state model.

---

## 🗄️ Database & Migrations (SQLAlchemy & PostGIS)
- **Async Database Sessions:**
  - Database access must use asynchronous engines (`postgresql+asyncpg`) and async session blocks.
  - Use the session factory helper inside `src/ai_agent/db/engine.py`.
- **Extensions:**
  - Database models support `pgvector` (`Vector` column type) and PostGIS (`Geometry` column type).
- **Migrations:**
  - Use Alembic for all schema changes. The `env.py` file is async-compatible, pulling credentials dynamically from settings.

---

## 🧪 Testing Guidelines
- Use `pytest-asyncio` for async tests.
- **Directory Structure:** The `tests/` tree must mirror `src/ai_agent/`. Place test files under `tests/unit/<module>/` or `tests/integration/<module>/` matching the source sub-package they cover (e.g., tests for `ai_agent.services.snowflake` live in `tests/unit/services/`). Root-level source modules (e.g., `config.py`) are tested directly under `tests/unit/`. Each new sub-directory requires an `__init__.py`.
- **Testcontainers:**
  - Database integration tests (`tests/test_db.py`) use `testcontainers` to launch Docker containers.
  - Integration database tests must fail gracefully / skip if the local Docker daemon is not accessible (e.g., inside shebang or socket permissions environments).

---

## 📝 Git Commit Guidelines
- **Commit Messages Structure:** When creating commits, write extensive but concise descriptions outlining **why** and **what** was changed.
- **Avoid Filenames:** Avoid using explicit code filenames in the commit description (e.g., list components, systems, or types of changes instead of specifying exact files like `pyproject.toml` or `src/ai_agent/config.py`).

