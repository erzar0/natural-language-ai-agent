# Reflection

A candid write-up of how this was built, the decisions behind it, and what I would do
with more time. See [`README.md`](README.md) for setup and architecture.

---

## 1. Development process & key architectural decisions

**Framing the real problem.** The user-facing task is "answer questions about US
population," but the actual hard problem is **schema grounding**: the Census dataset has
thousands of opaquely-named columns (`B19013e1` = median household income) spread across
many tables, keyed on a 12-digit FIPS Census Block Group code. An LLM cannot reliably
guess these. So most of my investment went into making sure the model *retrieves* the
right table/column/geography before it ever writes SQL.

**Two agents instead of one.** I split the work into a **planner** (decides *what* data
answers the question → a structured `QueryPlan`) and a **query agent** (decides *how* to
express it as Snowflake SQL and runs it). A single mega-prompt that does discovery,
geography resolution, SQL generation, execution, and explanation tends to be brittle and
hard to debug. Two focused agents with small prompts and a typed handoff (`QueryPlan`)
are easier to reason about, test, and improve in isolation.

**LangGraph for orchestration + self-correction.** The graph is `guardrail → planner →
query → verifier` with two conditional **retry edges** back to the planner — one when
execution *fails*, and one when the verifier judges a successful answer to be *wrong*.
This gives the system bounded self-correction without risking infinite loops, and crucially
guards against the most dangerous failure mode: SQL that runs cleanly but answers the wrong
question. A Pydantic `BaseModel` state schema keeps the whole pipeline typed.

**Guardrails as defence in depth, not a single prompt line.** Safety is enforced at two
independent layers: an input-guardrail agent that blocks off-topic / inappropriate /
injection messages *before* any work runs (failing open so it never silently drops valid
questions), and a deterministic read-only `SELECT`-only guard at the SQL boundary that
holds even if the planner is jailbroken. The guardrail short-circuits straight to `END`,
so blocked input costs one cheap classification call instead of the full pipeline.

**A verifier agent as an LLM-as-a-judge.** Rather than trusting the query agent's own
"success" flag, a separate verifier re-reads the original question against the plan, SQL,
and answer and renders an independent verdict. Separating *generation* from *evaluation*
is more reliable than asking one agent to grade itself, and keeping the verifier tool-less
and DB-less keeps it fast within the latency budget. When the retry budget is exhausted on
a still-unverified answer, the UI shows the answer with a caveat instead of presenting it
as trustworthy.

**Hybrid retrieval over the schema.** Column discovery uses BM25 + arctic embeddings
(`0.4·BM25 + 0.6·cosine`) over a *local* metadata corpus, so the planner's lookups are
fast and don't burn Snowflake round-trips. BM25 gates the candidate set so off-vocabulary
queries return nothing rather than vector noise. Pre-computing embeddings offline keeps
runtime light and lets the system degrade to BM25-only if embeddings are missing.

**Structured outputs everywhere.** Both agents return Pydantic models. This makes the UI
trivial (render `result.explanation`, expose `result.generated_sql`), makes failures
explicit (`success=False` + `error_message`), and makes testing deterministic.

**Cheap, fast model on purpose.** Gemini Flash Lite comfortably meets the 60-second
budget and keeps cost negligible. The architecture (separate planning + retrieval) means
a small model can succeed where it would fail unaided — the leverage is in the scaffolding,
not the model size.

**Operational story.** Containerized and deployed to Cloud Run with Terraform-managed
infra (Artifact Registry, least-privilege service account, Secret Manager). Secrets never
live in the image. Scale-to-zero keeps a demo cheap.

---

## 2. What I would improve or do differently with more time

- **Durable conversation memory.** Multi-turn context now works *within a session* — the
  recent thread is fed to the planner so follow-ups ("…and for 2020?") resolve. It is
  passed as formatted text, though; I'd move to LangGraph checkpointing so conversations
  survive restarts and the whole graph (not just the planner) sees structured history,
  and add summarization so long threads don't blow the context window.
- **Richer self-correction.** Today the retry budget is 1 and the retry loop is coarse:
  the verifier produces concrete `issues`, but those aren't yet fed back into the planner
  prompt, so the retry is a fresh attempt rather than a corrective one. I'd thread the
  Snowflake error and the verifier's issues into the retry so the planner/query agents fix
  the specific problem instead of rolling the dice again.
- **Caching & SQL validation.** Add a query/result cache for repeated questions, and a
  dry-run / EXPLAIN validation pass before executing generated SQL.
- **Result visualization.** For multi-row answers (e.g. per-state breakdowns), render
  tables/charts instead of prose.
- **Evaluation as a first-class loop.** Grow the gold-standard set and wire the
  LLM-judge eval into CI as a tracked accuracy metric, not just an opt-in test.
- **Streaming tokens.** The UI streams *node* events; streaming the final explanation
  token-by-token would improve perceived latency.

---

## 3. Edge cases & failure modes identified (and how they're handled)

**Handled:**
- **Off-topic / inappropriate / injection input** — the input-guardrail agent blocks it
  up front with a polite refusal and never runs the pipeline; it fails open on error.
- **Plausible-but-wrong answers** — the verifier agent catches answers where the SQL ran
  but addressed the wrong question (wrong geography, count-vs-rate, wrong year); these
  trigger a retry, and any answer that stays unverified is shown with a caveat.
- **Multi-turn follow-ups** — recent conversation history is fed to the planner so
  references to earlier turns resolve.
- **Unanswerable / out-of-scope questions** — prompts instruct the agent to decline and
  explain rather than fabricate; the result model carries `success=False`.
- **Mutating / injection-style SQL** — `execute_sql` enforces `SELECT`-only and a
  keyword denylist before anything reaches Snowflake.
- **Empty result sets** — surfaced explicitly ("0 rows") instead of an empty answer.
- **The FIPS row-multiplication trap** — joining ACS tables to the county FIPS table on
  state only silently multiplies every CBG row by the county count; the query prompt
  hard-codes the both-conditions join rule to prevent inflated sums.
- **Missing embeddings / model** — retrieval degrades to BM25-only.
- **Backend exceptions** — caught and shown as friendly UI errors, never a stack trace.

**Identified but not fully addressed:**
- **Ambiguous geography** — "Springfield" exists in many states; the agent picks a match
  rather than asking a clarifying question. A disambiguation turn would be better.
- **Underspecified year** — defaults to a single ACS vintage rather than confirming
  intent or comparing years.
- **Partial matches** — when only some of a question is answerable, the agent answers
  the answerable part but doesn't always clearly flag what it dropped.
- **Cross-vintage / decennial vs ACS confusion** — mixing ACS (B/C tables) and
  Redistricting (P-codes) in one question isn't robustly handled.
- **Retry exhaustion semantics** — after the budget is spent the user sees the failure,
  but the message could be more actionable ("try rephrasing with a specific county").
- **Concurrency** — a single shared Snowflake connection is fine for a demo but would
  need pooling under real concurrent load.

---

## 4. Testing approach & what I'd add

**Approach — split by determinism and cost:**

- **Unit tests (fast, no external deps)** target the logic where bugs are most damaging
  and most testable: graph routing / retry decisions, the read-only SQL guardrail
  (including rejection of mutating statements), plan serialization, and the hybrid search
  index (relevance, ranking order, empty-result behavior). They run in seconds with no
  credentials, so they gate every change and run in CI.
- **Integration tests (slow, live)** exercise the *whole* graph end-to-end against real
  Snowflake and grade outputs with an **LLM-as-a-judge** against hand-written
  gold-standard question / SQL / answer triples. SQL is judged on *semantic* equivalence
  (casing, aliases, whitespace ignored) and answers on *factual* equivalence — far more
  meaningful than string matching for non-deterministic LLM output. These auto-skip
  without credentials.

**Tradeoffs I accepted:** the agents themselves aren't unit-tested with mocked LLMs
(low value, high brittleness — prompt behavior is better validated by the integration
eval). The LLM-judge adds non-determinism and cost, which is why it's an opt-in
integration test rather than a blocking unit test.

**What I'd add:**
- A larger, categorized gold-standard set (by topic, geography granularity, and
  difficulty) with a scored accuracy report in CI.
- Adversarial / guardrail test cases (prompt injection, off-topic, unsafe) as explicit
  fixtures.
- Property-style tests on generated SQL (must be `SELECT`, must reference known tables).
- Latency regression tests asserting the 60-second budget.
- Snapshot tests for the planner's `QueryPlan` on a fixed question set to catch prompt
  drift.
