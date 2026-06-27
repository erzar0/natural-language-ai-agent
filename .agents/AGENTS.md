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

## 🧪 Testing Guidelines
- Use `pytest-asyncio` for async tests.

---

## 🎨 Code Style & Comments
- **No Decorative Header Comments:** Do not use block/section header comments (e.g., lines of hyphens, hashes, or stars like `# ---`).
- **Comments for Explanation Only:** Only write comments when explanation is genuinely required for non-self-explanatory code.

---

## 📝 Git Commit Guidelines
- **Commit Messages Structure:** When creating commits, write extensive but concise descriptions outlining **why** and **what** was changed.
- **Avoid Filenames:** Avoid using explicit code filenames in the commit description (e.g., list components, systems, or types of changes instead of specifying exact files like `pyproject.toml` or `src/ai_agent/config.py`).

