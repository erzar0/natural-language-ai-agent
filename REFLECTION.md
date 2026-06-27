# Reflection

An overview of architectural decisions, tradeoffs, and future improvements for the Census AI agent.

---

## 1. Key Architectural Decisions

*   **Problem Framing (Schema Grounding):** The primary challenge of the Census dataset is mapping fuzzy questions to thousands of cryptic column names (e.g., `B19013e1`) across tables. The design prioritizes robust *schema grounding* (table/column/geography discovery) before SQL generation.
*   **Dual-Agent Topology:** Split into a **Planner** (resolves columns/geography $\rightarrow$ outputs `QueryPlan`) and a **Query Agent** (translates the plan to Snowflake SQL $\rightarrow$ executes it). This avoids a single brittle, over-prompted execution stage and makes debugging/testing straightforward.
*   **Orchestration via LangGraph:** A stateful `guardrail → planner → query → verifier` pipeline. Includes a corrective retry loop that threads previous attempts, SQL errors, and verifier feedback back into the planner to self-correct within a retry budget.
*   **Defence Guardrails:** Input guardrails classify and block unsafe input up front (failing open if the LLM fails), while a deterministic python-level SQL check blocks mutating statements at runtime.
*   **LLM-as-a-Judge Verification:** A separate, tool-less verifier agent grades the output against the original user question to prevent hallucinated answers or SQL that ran cleanly but answered the wrong question.
*   **Hybrid Local Retrieval:** Resolves schema columns using a local index with BM25 + arctic embeddings (`0.4 * BM25 + 0.6 * cosine`), avoiding Snowflake round-trips during planning. Degrades to BM25-only if embeddings are missing.
*   **Scaffolding Over Scale:** Utilizes a lightweight, fast model (`gemini-flash-lite-latest`) combined with structured Pydantic inputs/outputs and robust pipeline orchestration.

---

## 2. Future Improvements (Given More Time)

1.  **Durable Conversation Memory:** Implement LangGraph checkpointing and state memory persistence (e.g., Firestore) so that session context survives application restarts.
2.  **SQL Validation Pass:** Integrate a query cache and run dry-run validation (`EXPLAIN`) before executing generated SQL on Snowflake.
3.  **Advanced Visualization:** Support rendering tabular tables and charts instead of prose for multi-row queries.
4.  **Token Streaming:** Support token-level explanation streaming in the UI to improve perceived latency.
5.  **CI/CD Accuracy Tracking:** Automate the LLM-judge integration test suite inside CI to track accuracy and prompt drift over time.

---

## 3. Edge Cases & Handled Scenarios

| Failure Mode / Edge Case | Handled? | Implementation Approach |
| :--- | :--- | :--- |
| **Off-Topic / Injection** | Yes | Input-guardrail agent short-circuits to END. |
| **Plausible-but-Wrong SQL** | Yes | LLM Verifier triggers corrective retries. |
| **Mutating SQL Attempts** | Yes | Denylist and SELECT-only regex at `execute_sql` execution level. |
| **Empty Results** | Yes | Explicitly surfaced as "0 rows" instead of fabrications. |
| **FIPS Row Multiplication** | Yes | Plan prompt enforces joining state + county code parameters. |
| **Ambiguous Geography** | Partial | Agent picks a guess; disambiguation prompt would be better. |
| **Underspecified Year** | Partial | Defaults to 2019 ACS; interactive confirmation would be better. |

---

## 4. Testing Approach

*   **Unit Tests (Fast, No Credentials):** Cover deterministic code paths—graph routing, plan serialization, input guardrail logic, hybrid search index ranking, and SQL safety blocks.
*   **Integration Tests (Slow, Live Connection):** Run the complete state machine against Snowflake. Gradings are performed by an **LLM-as-a-judge** evaluating semantic equivalence (ignoring whitespace/casing/aliases) and factual correctness.
*   **Tradeoffs:** Agent prompts are evaluated via integration suites rather than fragile mocks. The judge adds small non-determinism/cost, making it an opt-in run rather than a blocking unit test.
