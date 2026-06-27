# Census AI — Natural Language Chat Agent for US Census Data

An interactive, web-based chat agent that answers natural-language questions about the
US population, grounded in the **SafeGraph US Open Census Data** dataset on the
Snowflake Marketplace. Ask in plain English ("What is the median household income in
Travis County, Texas?") and the agent plans, writes, executes, and explains a real
Snowflake SQL query against live Census data.

> Built for the Snowflake Applied AI candidate assignment. See
> [`REFLECTION.md`](REFLECTION.md) for the architectural write-up, tradeoffs, and
> known limitations.

---

## Live Demo

| | |
|---|---|
| **URL** | _<add your Cloud Run URL here>_ |
| **Auth** | None — public, no login required |
| **Try asking** | "What is the total population of Colbert County, Alabama in 2019?" · "Median household income in Travis County, TX?" · "How many Spanish-speaking households are there in California?" · "What's the 2020 racial breakdown of the US?" |

The first request after a cold start may take a few extra seconds while the warehouse
resumes and the search index warms; subsequent answers return well within 60 seconds.

---

## What It Does

- **Grounded answers, never guesses.** Every numeric answer comes from a SQL query
  executed against Snowflake. The agent does not answer Census questions from the
  model's parametric memory.
- **Multi-turn context.** Recent conversation history is fed to the planner, so
  follow-ups that refer back ("…and for 2020?") are resolved against the earlier turn.
- **Graceful degradation.** If a question can't be mapped to the available tables, the
  agent says so clearly instead of hallucinating, returning empty output, or crashing.
- **Guardrails.** An input-guardrail agent blocks off-topic, inappropriate, and
  prompt-injection messages with a polite refusal *before* any query runs, and the SQL
  execution layer is independently hard-locked to read-only `SELECT` statements.
- **Transparency.** The UI shows a live "thinking" log (planning → SQL → execution),
  total elapsed time, and the exact generated SQL behind every answer.

---

## Architecture

The system is a **four-stage agent pipeline orchestrated by a LangGraph state machine**.
Each agent has a single, well-scoped responsibility, which keeps prompts focused and
makes each stage independently testable.

```
                        [ User Question ]
                               │
                               ▼
                    ┌─────────────────────┐
                    │   Guardrail Agent   │ ────(blocked)───► [ END ]
                    └──────────┬──────────┘
                               │ (allowed)
                               ▼
                    ┌─────────────────────┐     ◄───────────┐
      ┌────────────►│    Planner Agent    │                 │
      │             └──────────┬──────────┘                 │
      │                        │                            │
      │                  (creates plan)                     │
      │                        ▼                            │
      │             ┌─────────────────────┐                 │
 (fail & retry)     │     Query Agent     │                 │
      │             └──────────┬──────────┘                 │
      │                        │ (executes SQL)             │
      │                        ▼                            │
      │             ┌─────────────────────┐                 │
      └─────────────┤   Verifier Agent    │ ────(reject)────┘
                    └──────────┬──────────┘
                               │ (verified / budget exhausted)
                               ▼
                            [ END ]

  ┌───────────────────────┐              ┌───────────────────────┐
  │    Guardrail Agent    │              │     Planner Agent     │
  │     (PydanticAI)      │              │     (PydanticAI)      │
  │ ───────────────────── │              │ ───────────────────── │
  │ • Scope & safety check│              │ • Tools:              │
  │ • No tools/DB         │              │   - search_columns    │
  │ • Output: Guardrail   │              │   - search_fips       │
  │                       │              │ • Output: QueryPlan   │
  └───────────────────────┘              └──────────┬────────────┘
                                                    │
                                                    ▼
                                         ┌───────────────────────┐
                                         │  Hybrid Column Index  │
                                         │   BM25 + Embeddings   │
                                         └───────────────────────┘

  ┌───────────────────────┐              ┌───────────────────────┐
  │      Query Agent      │              │    Verifier Agent     │
  │     (PydanticAI)      │              │     (PydanticAI)      │
  │ ───────────────────── │              │ ───────────────────── │
  │ • Tools:              │              │ • Factual correctness │
  │   - execute_sql       │              │ • No tools/DB         │
  │     (read-only SELECT)│              │ • Output:             │
  │ • Output: QueryResult │              │   Verification        │
  └──────────┬────────────┘              └───────────────────────┘
              │
              ▼
  ┌───────────────────────┐
  │   Snowflake Service   │
  │   (US Census Data)    │
  └───────────────────────┘
```

### The agents

0. **Guardrail agent** — Runs first. Classifies the message as in-scope/safe or
   off-topic / inappropriate / prompt-injection and returns a `GuardrailDecision`. A
   blocked message short-circuits straight to `END` with a polite refusal, so the
   expensive pipeline never runs on garbage or unsafe input. It fails *open* (allows the
   message) if the check itself errors, with the read-only SQL guard as the backstop.

1. **Planner agent** — Reads the user's question (plus recent conversation history for
   follow-ups) and produces a structured `QueryPlan`
   (Pydantic model): target tables, relevant column codes, geographic filter, ACS year,
   aggregation hint, and a feasibility note. It does **not** write SQL. To pick the
   right Census column codes (there are tens of thousands) it calls:
   - `search_column_descriptions` — hybrid local search over column metadata (below).
   - `search_fips_codes` — resolves place names ("Travis County, Texas") to FIPS codes.

2. **Query agent** — Receives the serialized plan, writes a Snowflake `SELECT`, executes
   it via the `execute_sql` tool, and returns a `QueryAgentResult` (success flag,
   human-readable explanation, the generated SQL, and any error message).

3. **Verifier agent** — An **LLM-as-a-judge** that runs after a successful query. It
   re-reads the *original question* alongside the plan, the generated SQL, and the answer,
   and returns a `Verification` (verdict + reason + concrete issues). It catches answers
   that are confidently wrong — wrong geography scope, a count where a rate was asked, the
   wrong year/table, or claims the SQL could not produce. It uses no tools and no database
   access, so it stays fast and cheap. A rejected answer loops back to the planner; if the
   retry budget is exhausted, the answer is still shown but flagged with a caveat rather
   than presented as trustworthy.

### Why this shape

- **Separation of planning from generation** keeps each system prompt small and
  reliable. The planner reasons about *what* data answers the question; the query agent
  reasons about *how* to express it in Snowflake SQL. This is more robust than one giant
  prompt trying to do everything.
- **Two self-correction loops**, both bounded by `MAX_RETRIES`:
  - `route_after_query` — a *failed* query (bad SQL, error) loops back to the planner.
  - `route_after_verification` — a *plausible-but-wrong* answer that the verifier rejects
    also loops back to the planner. This guards against the dangerous case where the SQL
    runs cleanly but answers the wrong question.
- **Structured outputs end-to-end** (Pydantic models for `QueryPlan`, `QueryAgentResult`,
  and `Verification`) make the pipeline typed, testable, and predictable.

### Hybrid column search (the grounding layer)

The hardest part of Census SQL is mapping fuzzy human language ("median income") to the
exact, cryptic column code (`B19013e1`). Rather than send the entire schema to the LLM,
column descriptions are indexed locally and searched with a **hybrid retriever**:

```
final_score = 0.4 · BM25(normalized) + 0.6 · cosine(arctic-embed)
```

- **BM25** (`rank-bm25`) gives exact-term recall and gates the results — entries with no
  keyword overlap are dropped, so nonsense queries return nothing rather than vector
  noise.
- **Embeddings** (`Snowflake/snowflake-arctic-embed-l-v2.0`, pre-computed offline) add
  semantic recall for paraphrases.
- It **degrades gracefully** to BM25-only if the embedding cache or
  `sentence-transformers` is unavailable.

This keeps the planner's tool calls fast (no Snowflake round-trip for column discovery)
and grounded in the real schema.

### Tech stack

| Concern | Choice |
|---|---|
| Orchestration | **LangGraph** (stateful graph, retry loop) |
| Agents / structured output | **PydanticAI** |
| LLM | **Gemini Flash Lite** (`google:gemini-flash-lite-latest`) via PydanticAI / LiteLLM — fast, cheap, good enough for plan + SQL |
| Data warehouse | **Snowflake** (US Open Census Marketplace dataset) |
| Retrieval | `rank-bm25` + `sentence-transformers` (arctic-embed) |
| Web UI | **Streamlit** (chat interface, live thinking log) |
| Config | `pydantic-settings` + `.env` |
| Tooling | `uv`, `ruff`, `pyrefly`, `pytest` |
| Deploy | **Docker** → **GCP Cloud Run**, provisioned with **Terraform** |
| Observability | optional **LangSmith** tracing |

---

## Repository Layout

```
src/ai_agent/
├── app.py                 # Streamlit chat UI (live thinking log, elapsed time, SQL view)
├── config.py              # pydantic-settings (Snowflake + LangSmith env vars)
├── agents/
│   ├── graph.py           # LangGraph state machine: guardrail → planner → query → verifier
│   ├── guardrail_agent.py # Input guardrail (scope + safety) + GuardrailDecision model
│   ├── planner_agent.py   # Planner agent + QueryPlan output model
│   ├── query_agent.py     # Query agent + QueryAgentResult output model
│   └── verifier_agent.py  # Verifier agent (LLM-as-judge) + Verification output model
├── tools/
│   ├── planner_tools.py   # search_column_descriptions, search_fips_codes
│   └── query_tools.py     # execute_sql (read-only SELECT guardrail)
├── services/
│   ├── snowflake.py       # Snowflake connection lifecycle + sync/async query API
│   ├── column_index.py    # Hybrid BM25 + embedding search over column metadata
│   └── llm.py             # LiteLLM async wrapper (used by the LLM-judge eval)
├── prompts/               # System prompts (planner, query) + LLM-judge templates
└── sql/metadata.py        # Parameterized metadata lookup queries (FIPS, field descriptions)

tests/
├── unit/                  # Fast, no external deps (72 tests): routing, tools, search, guardrails
└── integration/           # Live Snowflake + LLM-as-judge eval (auto-skips without creds)

docs/
├── descriptions/json/     # Per-table column metadata (search corpus, 71 files)
└── embeddings/            # Pre-built embedding caches (.npy, git-ignored — regenerate locally)

infra/                     # Terraform: Cloud Run, Artifact Registry, Secret Manager
scripts/                   # build_embeddings.py, deploy.sh, data-gen / gold-standard helpers
Dockerfile                 # Container image for Cloud Run
```

---

## Running Locally

### Prerequisites

- [`uv`](https://docs.astral.sh/uv/) (`curl -LsSf https://astral.sh/uv/install.sh | sh`)
  — it will fetch the pinned Python 3.14.
- A free **Snowflake trial** with the
  *US Open Census Data — Neighborhood Insights (Free Dataset)* installed from the
  Marketplace.
- A **Google Gemini API key** (AI Studio).

### 1. Install dependencies

```bash
uv sync
```

### 2. Configure credentials

```bash
cp .env.example .env
```

Fill in `.env`:

```ini
SNOWFLAKE_ACCOUNT=...        # account identifier
SNOWFLAKE_USER=...
SNOWFLAKE_PASSWORD=...
SNOWFLAKE_WAREHOUSE=...      # e.g. COMPUTE_WH
SNOWFLAKE_DATABASE=US_OPEN_CENSUS_DATA__NEIGHBORHOOD_INSIGHTS__FREE_DATASET
SNOWFLAKE_SCHEMA=PUBLIC
GEMINI_API_KEY=...

# Optional tracing
LANGSMITH_TRACING=false
```

### 3. (Optional) Build the embedding cache

The agent works on BM25-only out of the box. To enable the semantic half of the hybrid
retriever, pre-compute embeddings once (requires the dev group, which includes
`sentence-transformers`):

```bash
uv run python scripts/build_embeddings.py
```

This writes `docs/embeddings/{year}_embeddings.npy` (git-ignored, regenerable).

### 4. Launch the app

```bash
uv run streamlit run src/ai_agent/app.py
```

Open <http://localhost:8501>.

---

## Testing

```bash
# Fast unit tests — no Snowflake or LLM required (72 tests)
uv run pytest tests/unit -q

# Full suite incl. live integration + LLM-as-judge (auto-skips without credentials)
uv run pytest

# Lint + type-check
uv run ruff check src/ tests/
uv run pyrefly check src/
```

**Testing strategy** (full discussion in [`REFLECTION.md`](REFLECTION.md)):

- **Unit tests** cover the deterministic, business-critical logic with no external
  dependencies: graph routing / retry decisions, the read-only SQL guardrail, plan
  serialization, and the hybrid search index (relevance + ranking). These run in
  seconds and gate every change.
- **Integration tests** run the full graph against live Snowflake and grade the result
  with an **LLM-as-a-judge** against a set of hand-written gold-standard
  question / SQL / answer triples — judging *semantic* SQL equivalence and *factual*
  answer equivalence, not brittle string matches. They skip automatically when
  credentials are absent, so the unit suite stays runnable anywhere (including CI
  without secrets).

---

## Deployment (GCP Cloud Run + Terraform)

The app ships as a container to Cloud Run, with all secrets stored in Secret Manager and
infrastructure defined as code.

```bash
cd infra
cp terraform.tfvars.example terraform.tfvars   # fill in project_id + Snowflake/Gemini secrets
terraform init && terraform apply

# Build, push, and roll out a new image:
../scripts/deploy.sh
```

Terraform provisions Artifact Registry, a least-privilege service account, the secrets,
and a publicly-invocable Cloud Run service (scale-to-zero). The deploy script builds the
`Dockerfile`, pushes it, and applies the new image tag. `terraform output -raw
service_url` prints the public URL.

---

## Guardrails & Safety

Defence in depth — multiple independent layers rather than one prompt instruction:

- **Input guardrail (scope + safety).** A dedicated guardrail agent runs first and blocks
  off-topic, inappropriate, and prompt-injection messages with a polite refusal before any
  planning or SQL happens. It fails *open* so an outage never silently swallows legitimate
  questions — the read-only SQL guard below remains as the hard backstop.
- **Read-only by construction.** `execute_sql` rejects any statement that isn't a
  `SELECT` and blocks a denylist of mutating keywords (`INSERT`, `UPDATE`, `DELETE`,
  `DROP`, `ALTER`, `TRUNCATE`, `CREATE`, `MERGE`) before anything reaches Snowflake — so
  even a jailbroken planner cannot mutate data.
- **Bounded error handling.** Failures (bad SQL, no rows, connection errors) are caught,
  surfaced as clear messages — without leaking raw exceptions to the user — and, within
  the retry budget, fed back to the planner for a second attempt rather than thrown.
- **Answer verification.** A dedicated verifier agent reviews every successful answer
  against the original question before it is shown. Rejected answers trigger a retry, and
  any answer that remains unverified is flagged with a caveat instead of being presented
  as trustworthy — a direct defence against confident hallucination.
- **Result truncation** caps the rows returned to the LLM, protecting both latency and
  token budgets.
