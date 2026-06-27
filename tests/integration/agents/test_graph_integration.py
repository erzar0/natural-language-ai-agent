"""Integration tests for the LangGraph orchestrator using LLM-as-a-judge."""

import asyncio
import json
from pathlib import Path

import pytest
from langchain_core.messages import HumanMessage

from ai_agent.agents.graph import AgentState, graph
from ai_agent.config import settings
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
    """Load the gold standards JSON file."""
    with GOLD_STANDARDS_PATH.open("r", encoding="utf-8") as f:
        return json.load(f)


async def run_judge_query(gold_query: str, generated_query: str) -> bool:
    """Use an LLM to judge SQL semantic equivalence."""
    prompt = f"""You are an expert SQL analyst.
Compare two SQL queries for semantic equivalence.
A query is equivalent if it achieves the same result logic (selects
equivalent columns, uses correct tables, joins, FIPS logic, and filters).
Note: Column name casing (B01001e1 vs B01001E1), aliases, table quoting,
whitespace, and minor syntax variations do not affect semantic equivalence.

Gold Query:
{gold_query}

Generated Query:
{generated_query}

Explain your reasoning, then output exactly:
VERDICT: EQUIVALENT
or
VERDICT: DIFFERENT
"""
    messages = [{"role": "user", "content": prompt}]
    response = await acompletion(
        model="vertex_ai/gemini-flash-lite-latest",
        messages=messages,
        temperature=0.0,
    )
    text = response.choices[0].message.content
    return "VERDICT: EQUIVALENT" in text


async def run_judge_explanation(gold_exp: str, generated_exp: str) -> bool:
    """Use an LLM to judge explanation factual equivalence."""
    prompt = f"""You are an expert census data analyst.
Compare the generated explanation with the gold standard explanation.
They are equivalent if they state the same facts, numbers, and answer
the same question.

Gold Explanation:
{gold_exp}

Generated Explanation:
{generated_exp}

Explain your reasoning, then output exactly:
VERDICT: EQUIVALENT
or
VERDICT: DIFFERENT
"""
    messages = [{"role": "user", "content": prompt}]
    response = await acompletion(
        model="vertex_ai/gemini-flash-lite-latest",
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
