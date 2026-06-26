# AI Agent — Python Skeleton

A production-ready Python skeleton project featuring a modern AI stack. Configured with Python 3.14, using `uv` as the package manager and `pyrefly` for ultra-fast type checking.

## 🛠️ Technology Stack

- **Core Runtime:** Python 3.14 (stable)
- **Package Management:** `uv` (extremely fast pip replacement and workspace tool)
- **Stateful LLM Orchestration:** `langgraph` (StateGraph workflow engine)
- **Structured LLM Orchestration:** `pydantic-ai` (structured agent outputs)
- **LLM Proxy Service:** `litellm` (async multi-provider endpoint calls)
- **Web UI Portal:** `streamlit` (sidebar-based admin/testing interface)
- **Sandbox Code Execution:** `e2b-code-interpreter` (sandboxed code execution runtime)
- **Quality Assurance:** `ruff` (linter & formatter) + `pyrefly` (Meta's Rust-based type checker)
- **Testing:** `pytest` (async testing)

---

## 📋 Prerequisites

- **WSL 2 / Linux** environment
- **uv** package manager (Install via: `curl -LsSf https://astral.sh/uv/install.sh | sh`)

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

### 3. Launch the Streamlit Portal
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
├── src/
│   └── ai_agent/
│       ├── agents/          # LangGraph stateful and PydanticAI structured agents
│       ├── services/        # LiteLLM client & E2B sandboxed execution wrappers
│       ├── app.py           # Streamlit Web UI application
│       └── config.py        # Pydantic-Settings environment loading
├── tests/
│   └── test_config.py       # Configuration unit tests
├── pyproject.toml           # Unified dependencies, ruff, and pyrefly settings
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
uv run pytest -v
```
