JUDGE_QUERY_PROMPT_TEMPLATE = """You are an expert SQL analyst.
Compare two SQL queries for semantic equivalence.
A query is equivalent if it achieves the same result logic (selects
equivalent columns, uses correct tables, joins, FIPS logic, and filters).
Note: Column name casing (B01001e1 vs B01001E1), aliases, table quoting,
whitespace, and minor syntax variations do not affect semantic equivalence.
Note: B01001e1 (Sex by Age Total) and B01003e1 (Total Population Total) are equivalent columns representing total population in table B01.

Gold Query:
{gold_query}

Generated Query:
{generated_query}

Explain your reasoning, then output exactly:
VERDICT: EQUIVALENT
or
VERDICT: DIFFERENT
"""

JUDGE_EXPLANATION_PROMPT_TEMPLATE = """You are an expert census data analyst.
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
