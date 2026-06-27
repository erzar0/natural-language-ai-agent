"""Unit tests for the verifier agent's prompt-building helper."""

from ai_agent.agents.planner_agent import QueryPlan
from ai_agent.agents.query_agent import QueryAgentResult
from ai_agent.agents.verifier_agent import Verification, build_verification_message


def _make_plan() -> QueryPlan:
    return QueryPlan(
        goal="Median household income in Travis County, Texas",
        target_tables=["2019_CBG_B19"],
        relevant_columns=["B19013e1"],
        geographic_filter="Travis County, Texas",
        year=2019,
    )


def _make_result() -> QueryAgentResult:
    return QueryAgentResult(
        success=True,
        explanation="The median household income is $75,000.",
        generated_sql='SELECT AVG(t."B19013e1") FROM "2019_CBG_B19" t',
    )


def test_build_verification_message_includes_all_parts() -> None:
    """The review prompt carries the question, plan goal, SQL, and answer."""
    msg = build_verification_message(
        "What is the median household income in Travis County, TX?",
        _make_plan(),
        _make_result(),
    )
    assert "What is the median household income in Travis County, TX?" in msg
    assert "Median household income in Travis County, Texas" in msg
    assert 'AVG(t."B19013e1")' in msg
    assert "$75,000" in msg


def test_build_verification_message_handles_missing_plan() -> None:
    """A missing plan degrades to 'none' rather than raising."""
    msg = build_verification_message("Any question?", None, _make_result())
    assert "PLAN GOAL: none" in msg


def test_verification_defaults_to_empty_issues() -> None:
    """A positive verdict carries no outstanding issues by default."""
    verdict = Verification(verified=True, reason="Looks correct.")
    assert verdict.issues == []
