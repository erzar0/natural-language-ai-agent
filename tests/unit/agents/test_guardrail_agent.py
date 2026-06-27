"""Unit tests for the input guardrail model and defaults."""

from ai_agent.agents.guardrail_agent import DEFAULT_REFUSAL, GuardrailDecision


def test_allowed_decision_defaults() -> None:
    """An allowed decision defaults to the on_topic category and no refusal."""
    decision = GuardrailDecision(allowed=True)
    assert decision.category == "on_topic"
    assert decision.refusal == ""


def test_blocked_decision_carries_refusal() -> None:
    """A blocked decision records its category and a user-facing refusal."""
    decision = GuardrailDecision(
        allowed=False,
        category="off_topic",
        refusal="I only answer US Census questions.",
    )
    assert decision.allowed is False
    assert decision.category == "off_topic"
    assert "Census" in decision.refusal


def test_default_refusal_is_nonempty_and_on_topic() -> None:
    """The fallback refusal mentions the assistant's actual scope."""
    assert DEFAULT_REFUSAL
    assert "Census" in DEFAULT_REFUSAL
