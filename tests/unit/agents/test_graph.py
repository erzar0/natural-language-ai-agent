"""Unit tests for graph.py — stream_graph, run_graph, and routing logic."""

from unittest.mock import patch

from langchain_core.messages import AIMessage, HumanMessage

from ai_agent.agents.graph import (
    MAX_RETRIES,
    AgentState,
    _question_with_context,
    route_after_guardrail,
    route_after_query,
    route_after_verification,
    stream_graph,
)
from ai_agent.agents.guardrail_agent import GuardrailDecision
from ai_agent.agents.planner_agent import QueryPlan
from ai_agent.agents.query_agent import QueryAgentResult
from ai_agent.agents.verifier_agent import Verification
from ai_agent.services.snowflake import SnowflakeService


def _make_snowflake() -> SnowflakeService:
    """Return an unconnected SnowflakeService suitable for state construction."""
    return SnowflakeService(account="test", user="test", password="test")


def _make_state(**overrides) -> AgentState:
    base = {
        "messages": [HumanMessage(content="test question")],
        "snowflake": _make_snowflake(),
        "plan": None,
        "result": None,
        "retry_count": 0,
    }
    base.update(overrides)
    return AgentState(**base)


def _make_plan() -> QueryPlan:
    return QueryPlan(
        goal="Total population of Texas",
        target_tables=["2020_CBG_B01", "2020_METADATA_CBG_FIPS_CODES"],
        relevant_columns=["B01001e1"],
        geographic_filter="Texas",
        year=2020,
    )


def _make_result(success: bool = True) -> QueryAgentResult:
    return QueryAgentResult(
        success=success,
        explanation="Texas population is 29 million." if success else "Query failed.",
        generated_sql='SELECT SUM(t."B01001e1") FROM "2020_CBG_B01" t',
    )


def _make_verification(verified: bool = True) -> Verification:
    return Verification(
        verified=verified,
        reason="Answer matches the question." if verified else "Wrong geography.",
        issues=[] if verified else ["Filtered by state, not county."],
    )


def test_route_guardrail_allowed_goes_to_planner() -> None:
    """An allowed question proceeds to the planner."""
    state = _make_state(guardrail=GuardrailDecision(allowed=True))
    assert route_after_guardrail(state) == "planner"


def test_route_guardrail_blocked_goes_to_end() -> None:
    """A blocked question short-circuits to END."""
    state = _make_state(
        guardrail=GuardrailDecision(
            allowed=False, category="off_topic", refusal="Out of scope."
        )
    )
    assert route_after_guardrail(state) == "__end__"


def test_route_guardrail_missing_defaults_to_planner() -> None:
    """A missing verdict fails open and proceeds to the planner."""
    state = _make_state(guardrail=None)
    assert route_after_guardrail(state) == "planner"


def test_question_with_context_single_turn() -> None:
    """A first question with no history is passed through unchanged."""
    state = _make_state(messages=[HumanMessage(content="population of Texas?")])
    assert _question_with_context(state) == "population of Texas?"


def test_question_with_context_includes_prior_turns() -> None:
    """A follow-up carries the prior exchange so references can be resolved."""
    state = _make_state(
        messages=[
            HumanMessage(content="population of Texas in 2019?"),
            AIMessage(content="29 million"),
            HumanMessage(content="and for 2020?"),
        ]
    )
    prompt = _question_with_context(state)
    assert "population of Texas in 2019?" in prompt
    assert "29 million" in prompt
    assert "Current question: and for 2020?" in prompt


def test_question_with_context_includes_retry_feedback() -> None:
    """A retry turn carries the failure details to correct the query plan."""
    state = _make_state(
        messages=[HumanMessage(content="population of Texas?")],
        retry_count=1,
        plan=QueryPlan(
            goal="Get population of Texas",
            target_tables=["2019_CBG_B01"],
            relevant_columns=["B01001e1"],
            year=2019,
        ),
        result=QueryAgentResult(
            success=False,
            generated_sql="SELECT sum(B01001e1) FROM B01",
            error_message="Table B01 not found",
            explanation="Query failed.",
        ),
        verification=Verification(verified=False, reason="Incorrect table used"),
    )
    prompt = _question_with_context(state)
    assert "⚠️ PREVIOUS ATTEMPT FAILED" in prompt
    assert "Previous Plan Goal: Get population of Texas" in prompt
    assert "Target Tables proposed: 2019_CBG_B01" in prompt
    assert "Snowflake Execution Error: Table B01 not found" in prompt


def test_route_success_goes_to_verifier() -> None:
    """A successful result is sent to the verifier for review."""
    state = _make_state(result=_make_result(success=True), retry_count=1)
    assert route_after_query(state) == "verifier"


def test_route_failure_with_budget_goes_to_planner() -> None:
    """Failed result with retries remaining routes back to planner."""
    state = _make_state(result=_make_result(success=False), retry_count=1)
    assert route_after_query(state) == "planner"


def test_route_failure_budget_exhausted_goes_to_end() -> None:
    """Failed result with no retries left routes to END."""
    state = _make_state(result=_make_result(success=False), retry_count=MAX_RETRIES + 1)
    assert route_after_query(state) == "__end__"


def test_route_no_result_goes_to_end() -> None:
    """No result (None) terminates rather than routing to the verifier."""
    state = _make_state(result=None, retry_count=0)
    assert route_after_query(state) == "__end__"


def test_route_verified_goes_to_end() -> None:
    """A verified answer terminates the graph."""
    state = _make_state(verification=_make_verification(verified=True), retry_count=1)
    assert route_after_verification(state) == "__end__"


def test_route_rejected_with_budget_goes_to_planner() -> None:
    """A rejected answer with retries remaining loops back to the planner."""
    state = _make_state(verification=_make_verification(verified=False), retry_count=1)
    assert route_after_verification(state) == "planner"


def test_route_rejected_budget_exhausted_goes_to_end() -> None:
    """A rejected answer with no retries left terminates rather than looping."""
    state = _make_state(
        verification=_make_verification(verified=False), retry_count=MAX_RETRIES + 1
    )
    assert route_after_verification(state) == "__end__"


def test_route_no_verification_goes_to_end() -> None:
    """Missing verification is treated as not-rejected and terminates."""
    state = _make_state(verification=None, retry_count=0)
    assert route_after_verification(state) == "__end__"


def _fake_astream(chunks):
    """Return an async generator that yields the given chunks."""

    async def _gen(_state):
        for chunk in chunks:
            yield chunk

    return _gen


def test_stream_graph_yields_planner_and_query_events() -> None:
    """stream_graph yields (node_name, output) tuples for planner and query nodes."""
    plan = _make_plan()
    result = _make_result()

    fake_chunks = [
        {"planner": {"plan": plan}},
        {"query": {"result": result, "retry_count": 1}},
    ]

    with patch("ai_agent.agents.graph.graph") as mock_graph:
        mock_graph.astream = _fake_astream(fake_chunks)
        events = list(stream_graph(_make_state()))

    assert len(events) == 2
    assert events[0] == ("planner", {"plan": plan})
    assert events[1] == ("query", {"result": result, "retry_count": 1})


def test_stream_graph_empty_run() -> None:
    """stream_graph handles a graph that emits no chunks."""
    with patch("ai_agent.agents.graph.graph") as mock_graph:
        mock_graph.astream = _fake_astream([])
        events = list(stream_graph(_make_state()))

    assert events == []


def test_stream_graph_multi_node_chunk() -> None:
    """stream_graph flattens chunks that contain multiple node outputs."""
    plan = _make_plan()
    result = _make_result()

    # Single chunk with both nodes (unusual but possible)
    fake_chunks = [{"planner": {"plan": plan}, "query": {"result": result}}]

    with patch("ai_agent.agents.graph.graph") as mock_graph:
        mock_graph.astream = _fake_astream(fake_chunks)
        events = list(stream_graph(_make_state()))

    assert len(events) == 2
    node_names = {name for name, _ in events}
    assert node_names == {"planner", "query"}


def test_stream_graph_stops_on_exception() -> None:
    """stream_graph stops cleanly when the async generator raises.

    The internal finally clause sends the sentinel so the caller is never stuck,
    and events emitted before the error are still yielded.
    """

    async def _failing_astream(_state):
        yield {"planner": {"plan": _make_plan()}}
        raise RuntimeError("Simulated failure")

    with patch("ai_agent.agents.graph.graph") as mock_graph:
        mock_graph.astream = _failing_astream
        events = list(stream_graph(_make_state()))

    # The one event before the failure is still delivered; stream then stops.
    assert len(events) == 1
    assert events[0][0] == "planner"
