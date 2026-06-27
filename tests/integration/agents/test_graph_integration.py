"""Integration tests for the LangGraph orchestrator using LLM-as-a-judge."""

import asyncio
import json
import random
from pathlib import Path

import pytest
from langchain_core.messages import HumanMessage

from ai_agent.agents.graph import AgentState, graph
from ai_agent.config import settings
from ai_agent.prompts.judge_prompts import (
    JUDGE_EXPLANATION_PROMPT_TEMPLATE,
    JUDGE_QUERY_PROMPT_TEMPLATE,
)
from ai_agent.services.llm import acompletion
from ai_agent.services.snowflake import SnowflakeService

pytestmark = pytest.mark.skipif(
    not all(
        [
            settings.snowflake_account,
            settings.snowflake_user,
            settings.snowflake_password,
        ]
    ),
    reason="Snowflake credentials not configured in environment",
)

GOLD_STANDARDS_PATH = Path(__file__).parent / "gold_standards.json"


def load_gold_standards():
    """Load one random gold standard case."""
    with GOLD_STANDARDS_PATH.open("r", encoding="utf-8") as f:
        cases = json.load(f)
    return [random.choice(cases)]


async def run_judge_query(gold_query: str, generated_query: str) -> bool:
    """Use an LLM to judge SQL semantic equivalence."""
    prompt = JUDGE_QUERY_PROMPT_TEMPLATE.format(
        gold_query=gold_query,
        generated_query=generated_query,
    )
    messages = [{"role": "user", "content": prompt}]
    response = await acompletion(
        model="gemini/gemini-flash-lite-latest",
        messages=messages,
        temperature=0.0,
    )
    text = response.choices[0].message.content
    return "VERDICT: EQUIVALENT" in text


async def run_judge_explanation(gold_exp: str, generated_exp: str) -> bool:
    """Use an LLM to judge explanation factual equivalence."""
    prompt = JUDGE_EXPLANATION_PROMPT_TEMPLATE.format(
        gold_exp=gold_exp,
        generated_exp=generated_exp,
    )
    messages = [{"role": "user", "content": prompt}]
    response = await acompletion(
        model="gemini/gemini-flash-lite-latest",
        messages=messages,
        temperature=0.0,
    )
    text = response.choices[0].message.content
    return "VERDICT: EQUIVALENT" in text


@pytest.fixture(scope="module")
def snowflake_service() -> SnowflakeService:
    """Fixture providing a SnowflakeService instance."""
    return SnowflakeService()


@pytest.mark.asyncio
@pytest.mark.parametrize("gold_case", load_gold_standards())
async def test_graph_cases_with_judge(
    snowflake_service: SnowflakeService, gold_case: dict
) -> None:
    """Verify end-to-end graph output against the gold standard using LLM-as-a-judge."""
    # Sleep to avoid rate limits
    await asyncio.sleep(15)

    async with snowflake_service as svc:
        initial_state = AgentState(
            messages=[HumanMessage(content=gold_case["question"])],
            snowflake=svc,
        )

        result_state = await graph.ainvoke(initial_state)

        assert result_state["plan"] is not None
        assert result_state["result"] is not None
        assert result_state["result"].success is True
        assert result_state["result"].generated_sql is not None
        assert result_state["result"].explanation is not None

        # Run LLM-as-a-judge validation
        sql_equivalent = await run_judge_query(
            gold_case["query"], result_state["result"].generated_sql
        )
        assert sql_equivalent, (
            f"Generated SQL was judged as different.\n"
            f"Gold: {gold_case['query']}\n"
            f"Gen: {result_state['result'].generated_sql}"
        )

        exp_equivalent = await run_judge_explanation(
            gold_case["explanation"], result_state["result"].explanation
        )
        assert exp_equivalent, (
            f"Generated explanation was judged as different.\n"
            f"Gold: {gold_case['explanation']}\n"
            f"Gen: {result_state['result'].explanation}"
        )
