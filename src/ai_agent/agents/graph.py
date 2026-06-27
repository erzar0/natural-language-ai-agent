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

    START → planner_node → query_node ─┬─ (success / retries exhausted) → END
                          ▲            └─ (failure + retry available)  → planner_node

- ``planner_node``: runs :data:`~ai_agent.agents.planner_agent.planner_agent`
  and writes a :class:`~ai_agent.agents.planner_agent.QueryPlan` into state.
- ``query_node``: runs :data:`~ai_agent.agents.query_agent.query_agent` using
  the serialised plan and writes a
  :class:`~ai_agent.agents.query_agent.QueryAgentResult` into state.
- ``route_after_query``: if the query agent fails and fewer than
  :data:`MAX_RETRIES` attempts have been made, the graph loops back to the
  planner so it can revise its table/column selection.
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

from ai_agent.agents.planner_agent import QueryPlan, planner_agent
from ai_agent.agents.query_agent import (
    QueryAgentResult,
    build_plan_message,
    query_agent,
)
from ai_agent.services.snowflake import SnowflakeService

logger = logging.getLogger(__name__)

MAX_RETRIES = 1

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

    plan: QueryPlan | None = Field(default=None)
    """Structured query plan produced by the planner agent."""

    result: QueryAgentResult | None = Field(default=None)
    """Final answer produced by the SQL query agent."""

    retry_count: int = Field(default=0)
    """Number of planner→query cycles attempted so far."""

    model_config = {"arbitrary_types_allowed": True}



async def planner_node(state: AgentState) -> dict:
    """Run the planner agent and return an updated ``plan``.

    Extracts the latest human message from the conversation history and uses
    it as the natural-language question for :data:`planner_agent`.
    """
    # Find the most recent human message to use as the question
    user_question = str(
        next(
            (
                m.content
                for m in reversed(state.messages)
                if isinstance(m, HumanMessage)
            ),
            "",
        )
    )
    logger.info("Planner node — question: %.120s", user_question)

    run = await planner_agent.run(
        user_question,
        deps=state.snowflake,
        model="google:gemini-flash-lite-latest",
    )
    plan: QueryPlan = run.output  # pyrefly: ignore
    logger.info(
        "Planner node — produced plan: tables=%s", plan.target_tables
    )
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
        model="google:gemini-flash-lite-latest",
    )
    result: QueryAgentResult = run.output  # pyrefly: ignore
    logger.info(
        "Query node — success=%s retries_used=%d", result.success, state.retry_count
    )
    return {"result": result, "retry_count": state.retry_count + 1}



def route_after_query(
    state: AgentState,
) -> Literal["planner", "__end__"]:
    """Decide whether to retry via the planner or terminate.

    Returns ``"planner"`` when the query agent reported failure and the retry
    budget has not been exhausted; otherwise returns ``END`` (``"__end__"``).
    """
    failed = state.result is not None and not state.result.success
    budget_remaining = state.retry_count <= MAX_RETRIES

    if failed and budget_remaining:
        logger.info(
            "Query failed — routing back to planner (attempt %d/%d)",
            state.retry_count,
            MAX_RETRIES,
        )
        return "planner"

    return END  # pyrefly: ignore


_builder = StateGraph(AgentState)

_builder.add_node("planner", planner_node)
_builder.add_node("query", query_node)

_builder.add_edge(START, "planner")
_builder.add_edge("planner", "query")
_builder.add_conditional_edges(
    "query",
    route_after_query,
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
