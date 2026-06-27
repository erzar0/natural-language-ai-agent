"""LangGraph state machine orchestrating the planner → query agent pipeline.

The compiled :data:`graph` is the single entry point for the full two-agent
pipeline.  Callers create an :class:`AgentState` with the user message and an
open :class:`~ai_agent.services.snowflake.SnowflakeService` instance, then
invoke the graph:

.. code-block:: python

    import asyncio
    from langchain_core.messages import HumanMessage
    from ai_agent.agents.graph import AgentState, graph
    from ai_agent.services.snowflake import SnowflakeService

    with SnowflakeService() as svc:
        state = AgentState(
            messages=[
                HumanMessage(content="What is the poverty rate in Travis County?")
            ],
            snowflake=svc,
        )
        result = asyncio.run(graph.ainvoke(state))

Graph topology
--------------
::

    START → guardrail ─(blocked)──────────────────────────────────────► END
               │
            (allowed)
               ▼
            planner → query ──(failure + retry)───────────────► planner
                        │                                          ▲
                        └─(success)─► verifier ──(rejected + retry)┘
                                         │
                                         └─(verified / retries exhausted) → END

- ``guardrail_node``: runs
  :data:`~ai_agent.agents.guardrail_agent.guardrail_agent` to block off-topic,
  inappropriate, or prompt-injection messages before any expensive work runs.
- ``planner_node``: runs :data:`~ai_agent.agents.planner_agent.planner_agent`
  and writes a :class:`~ai_agent.agents.planner_agent.QueryPlan` into state.
- ``query_node``: runs :data:`~ai_agent.agents.query_agent.query_agent` using
  the serialised plan and writes a
  :class:`~ai_agent.agents.query_agent.QueryAgentResult` into state.
- ``verifier_node``: runs
  :data:`~ai_agent.agents.verifier_agent.verifier_agent`, an LLM-as-a-judge that
  checks the answer against the original question and writes a
  :class:`~ai_agent.agents.verifier_agent.Verification` into state.
- ``route_after_query``: a failed query loops back to the planner (within
  :data:`MAX_RETRIES`); a successful query proceeds to the verifier.
- ``route_after_verification``: a rejected answer loops back to the planner
  (within :data:`MAX_RETRIES`) so it can revise its table/column selection;
  otherwise the graph terminates.
"""

from __future__ import annotations

import asyncio
import logging
import queue
import threading
from collections.abc import Iterator
from typing import Annotated, Any, Literal

from langchain_core.messages import AnyMessage, HumanMessage
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from pydantic import BaseModel, Field

from ai_agent.agents.guardrail_agent import (
    DEFAULT_REFUSAL,
    GuardrailDecision,
    guardrail_agent,
)
from ai_agent.agents.planner_agent import QueryPlan, planner_agent
from ai_agent.agents.query_agent import (
    QueryAgentResult,
    build_plan_message,
    query_agent,
)
from ai_agent.agents.verifier_agent import (
    Verification,
    build_verification_message,
    verifier_agent,
)
from ai_agent.config import Constants
from ai_agent.services.snowflake import SnowflakeService

logger = logging.getLogger(__name__)

MAX_RETRIES = Constants.MAX_RETRIES


class AgentState(BaseModel):
    """Shared state passed between every node in the graph.

    LangGraph merges node return dicts into this model after each step.
    The ``messages`` field uses :func:`~langgraph.graph.message.add_messages`
    as its reducer so new messages are appended rather than replaced.
    """

    messages: Annotated[list[AnyMessage], add_messages] = Field(default_factory=list)
    """Full conversation history, including human and assistant turns."""

    snowflake: SnowflakeService = Field(...)
    """Live Snowflake connection injected by the caller before invocation."""

    guardrail: GuardrailDecision | None = Field(default=None)
    """Input-guardrail verdict for the current question."""

    plan: QueryPlan | None = Field(default=None)
    """Structured query plan produced by the planner agent."""

    result: QueryAgentResult | None = Field(default=None)
    """Final answer produced by the SQL query agent."""

    verification: Verification | None = Field(default=None)
    """Verdict from the verifier agent on the most recent answer."""

    retry_count: int = Field(default=0)
    """Number of planner→query cycles attempted so far."""

    model_config = {"arbitrary_types_allowed": True}


HISTORY_TURNS = Constants.HISTORY_TURNS
"""Number of prior conversation messages fed to the planner for context."""


def _latest_question(state: AgentState) -> str:
    """Return the most recent human message, used as the natural-language question."""
    return str(
        next(
            (
                m.content
                for m in reversed(state.messages)
                if isinstance(m, HumanMessage)
            ),
            "",
        )
    )


def _question_with_context(state: AgentState) -> str:
    """Build the planner prompt with question, prior turns, and retry context.

    If state.retry_count > 0, we append information about the previous failed attempt
    so the planner can perform corrective reasoning.
    """
    question = _latest_question(state)
    prior = state.messages[:-1][-HISTORY_TURNS:]

    if not prior and state.retry_count == 0:
        return question

    prompt_parts = []
    if prior:
        lines = []
        for m in prior:
            role = "User" if isinstance(m, HumanMessage) else "Assistant"
            lines.append(f"{role}: {str(m.content).strip()}")
        history = "\n".join(lines)
        prompt_parts.append(
            "Conversation so far (for context — resolve any references in the current "
            f"question against it):\n{history}"
        )

    prompt_parts.append(f"Current question: {question}")

    # Add retry / self-correction context if we are on a retry loop
    if state.retry_count > 0 and state.plan is not None:
        retry_context = [
            "\n⚠️ PREVIOUS ATTEMPT FAILED. "
            "Please revise your query plan based on this feedback:"
        ]
        retry_context.append(f"- Previous Plan Goal: {state.plan.goal}")
        retry_context.append(
            f"- Target Tables proposed: {', '.join(state.plan.target_tables)}"
        )
        retry_context.append(
            f"- Relevant Columns proposed: {', '.join(state.plan.relevant_columns)}"
        )

        if state.result is not None:
            if not state.result.success:
                retry_context.append(f"- Generated SQL: {state.result.generated_sql}")
                retry_context.append(
                    f"- Snowflake Execution Error: {state.result.error_message}"
                )
            else:
                retry_context.append(f"- Generated SQL: {state.result.generated_sql}")
                retry_context.append(f"- Executed Answer: {state.result.explanation}")
                if state.verification is not None and not state.verification.verified:
                    retry_context.append(
                        f"- Verifier Rejection Reason: {state.verification.reason}"
                    )

        prompt_parts.append("\n".join(retry_context))

    return "\n\n".join(prompt_parts)


async def guardrail_node(state: AgentState) -> dict:
    """Classify the user's question and block off-topic or unsafe input.

    On any error the message is allowed through (fail-open) so a guardrail
    outage never silently swallows legitimate questions; downstream agents and
    the read-only SQL guard remain as defence in depth.
    """
    question = _latest_question(state)
    try:
        run = await guardrail_agent.run(
            question,
            model=Constants.AGENT_MODEL,
        )
        decision: GuardrailDecision = run.output  # pyrefly: ignore
    except Exception:
        logger.warning("Guardrail check failed — allowing through", exc_info=True)
        return {"guardrail": GuardrailDecision(allowed=True)}

    if not decision.allowed and not decision.refusal.strip():
        decision.refusal = DEFAULT_REFUSAL
    logger.info(
        "Guardrail node — allowed=%s category=%s", decision.allowed, decision.category
    )
    return {"guardrail": decision}


async def planner_node(state: AgentState) -> dict:
    """Run the planner agent and return an updated ``plan``.

    Feeds the latest human message plus recent conversation history to
    :data:`planner_agent` so multi-turn follow-ups resolve correctly.
    """
    prompt = _question_with_context(state)
    logger.info("Planner node — question: %.120s", _latest_question(state))

    run = await planner_agent.run(
        prompt,
        deps=state.snowflake,
        model=Constants.AGENT_MODEL,
    )
    plan: QueryPlan = run.output  # pyrefly: ignore
    logger.info("Planner node — produced plan: tables=%s", plan.target_tables)
    return {"plan": plan}


async def query_node(state: AgentState) -> dict:
    """Run the SQL query agent and return an updated ``result``.

    Serialises the current :attr:`AgentState.plan` into a structured prompt
    string via :func:`~ai_agent.agents.query_agent.build_plan_message` and
    passes it to :data:`query_agent`.
    """
    assert state.plan is not None, (
        "query_node called before planner_node produced a plan"
    )
    plan_message = build_plan_message(state.plan)
    logger.info("Query node — executing plan for goal: %.120s", state.plan.goal)

    run = await query_agent.run(
        plan_message,
        deps=state.snowflake,
        model=Constants.AGENT_MODEL,
    )
    result: QueryAgentResult = run.output  # pyrefly: ignore
    logger.info(
        "Query node — success=%s retries_used=%d", result.success, state.retry_count
    )
    return {"result": result, "retry_count": state.retry_count + 1}


async def verifier_node(state: AgentState) -> dict:
    """Run the verifier agent and return an updated ``verification``.

    Re-reads the user's question alongside the plan, generated SQL, and answer
    and decides whether the answer can be trusted.
    """
    assert state.result is not None, (
        "verifier_node called before query_node produced a result"
    )
    message = build_verification_message(
        _latest_question(state), state.plan, state.result
    )
    run = await verifier_agent.run(
        message,
        model=Constants.AGENT_MODEL,
    )
    verification: Verification = run.output  # pyrefly: ignore
    logger.info(
        "Verifier node — verified=%s reason=%.120s",
        verification.verified,
        verification.reason,
    )
    return {"verification": verification}


def route_after_guardrail(state: AgentState) -> Literal["planner", "__end__"]:
    """Proceed to the planner when the question is allowed, otherwise terminate.

    A blocked question carries its user-facing refusal in
    :attr:`AgentState.guardrail` and short-circuits straight to ``END``.
    """
    if state.guardrail is not None and not state.guardrail.allowed:
        logger.info(
            "Guardrail blocked question (category=%s)", state.guardrail.category
        )
        return END  # pyrefly: ignore
    return "planner"


def route_after_query(
    state: AgentState,
) -> Literal["planner", "verifier", "__end__"]:
    """Route a successful query to verification, or retry/terminate on failure.

    A failed query loops back to the planner while the retry budget remains and
    terminates once it is exhausted. A successful query proceeds to the verifier.
    """
    if state.result is None:
        return END  # pyrefly: ignore

    budget_remaining = state.retry_count <= MAX_RETRIES

    if not state.result.success:
        if budget_remaining:
            logger.info(
                "Query failed — routing back to planner (attempt %d/%d)",
                state.retry_count,
                MAX_RETRIES,
            )
            return "planner"
        return END  # pyrefly: ignore

    return "verifier"


def route_after_verification(
    state: AgentState,
) -> Literal["planner", "__end__"]:
    """Retry via the planner when the answer is rejected, otherwise terminate.

    Returns ``"planner"`` when the verifier rejected the answer and the retry
    budget has not been exhausted; otherwise returns ``END`` (``"__end__"``).
    """
    rejected = state.verification is not None and not state.verification.verified
    budget_remaining = state.retry_count <= MAX_RETRIES

    if rejected and budget_remaining:
        logger.info(
            "Answer rejected by verifier — routing back to planner "
            "(attempt %d/%d): %.120s",
            state.retry_count,
            MAX_RETRIES,
            state.verification.reason if state.verification else "",
        )
        return "planner"

    return END  # pyrefly: ignore


_builder = StateGraph(AgentState)

_builder.add_node("guardrail", guardrail_node)
_builder.add_node("planner", planner_node)
_builder.add_node("query", query_node)
_builder.add_node("verifier", verifier_node)

_builder.add_edge(START, "guardrail")
_builder.add_conditional_edges(
    "guardrail",
    route_after_guardrail,
    {"planner": "planner", END: END},
)
_builder.add_edge("planner", "query")
_builder.add_conditional_edges(
    "query",
    route_after_query,
    {"planner": "planner", "verifier": "verifier", END: END},
)
_builder.add_conditional_edges(
    "verifier",
    route_after_verification,
    {"planner": "planner", END: END},
)

graph = _builder.compile()
"""Compiled LangGraph graph.  Import and invoke this object directly."""


class _LoopContainer:
    loop: asyncio.AbstractEventLoop | None = None
    thread: threading.Thread | None = None


_container = _LoopContainer()


def _get_persistent_loop() -> asyncio.AbstractEventLoop:
    if _container.loop is None:
        _container.loop = asyncio.new_event_loop()
        _container.thread = threading.Thread(
            target=_container.loop.run_forever,
            name="ai_agent_asyncio_loop",
            daemon=True,
        )
        _container.thread.start()
    return _container.loop


def run_graph(state: AgentState) -> AgentState:
    """Synchronous wrapper around :func:`graph.ainvoke`."""
    loop = _get_persistent_loop()
    future = asyncio.run_coroutine_threadsafe(graph.ainvoke(state), loop)
    raw: dict = future.result()  # pyrefly: ignore
    return AgentState.model_validate(raw)


def stream_graph(state: AgentState) -> Iterator[tuple[str, dict[str, Any]]]:
    """Stream node-completion events from the graph synchronously.

    Yields ``(node_name, node_output_dict)`` tuples as each node finishes,
    allowing callers to update a UI incrementally with accurate per-step timing.
    Runs the async generator on the persistent background event loop and
    bridges results to the calling thread via a ``queue.Queue``.
    """
    q: queue.Queue[tuple[str, dict[str, Any]] | None] = queue.Queue()
    loop = _get_persistent_loop()

    async def _collect() -> None:
        try:
            async for chunk in graph.astream(state):
                for node_name, node_output in chunk.items():
                    q.put((node_name, node_output))
        finally:
            q.put(None)  # sentinel — always signal done even on error

    asyncio.run_coroutine_threadsafe(_collect(), loop)

    while True:
        item = q.get()
        if item is None:
            break
        yield item
