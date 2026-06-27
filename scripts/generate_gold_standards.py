#!/usr/bin/env python3
"""Script to execute gold standard queries against Snowflake and save results."""

import json
import logging
from decimal import Decimal
from pathlib import Path

from ai_agent.services.snowflake import SnowflakeService

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

GOLD_STANDARDS_PATH = Path("tests/integration/agents/gold_standards.json")

TEST_CASES_TEMPLATES = [
    {
        "question": "What is the total population of Colbert County, Alabama in 2019?",
        "query_template": (
            'SELECT SUM(t."B01001e1") as total_population '
            'FROM "{db}"."{schema}"."2019_CBG_B01" t '
            'JOIN "{db}"."{schema}"."2019_METADATA_CBG_FIPS_CODES" f '
            "ON SUBSTRING(t.CENSUS_BLOCK_GROUP, 1, 2) = f.STATE_FIPS "
            "AND SUBSTRING(t.CENSUS_BLOCK_GROUP, 3, 3) = f.COUNTY_FIPS "
            "WHERE f.STATE = 'AL' AND f.COUNTY = 'Colbert County'"
        ),
    },
    {
        "question": "What is the median household income in Travis County, Texas in 2019?",
        "query_template": (
            'SELECT AVG(t."B19013e1") as avg_median_income '
            'FROM "{db}"."{schema}"."2019_CBG_B19" t '
            'JOIN "{db}"."{schema}"."2019_METADATA_CBG_FIPS_CODES" f '
            "ON SUBSTRING(t.CENSUS_BLOCK_GROUP, 1, 2) = f.STATE_FIPS "
            "AND SUBSTRING(t.CENSUS_BLOCK_GROUP, 3, 3) = f.COUNTY_FIPS "
            "WHERE f.STATE = 'TX' AND f.COUNTY = 'Travis County'"
        ),
    },
    {
        "question": "How many households speak Spanish in Colbert County, Alabama in 2019?",
        "query_template": (
            'SELECT SUM(t."C16002e3") as spanish_speaking_households '
            'FROM "{db}"."{schema}"."2019_CBG_C16" t '
            'JOIN "{db}"."{schema}"."2019_METADATA_CBG_FIPS_CODES" f '
            "ON SUBSTRING(t.CENSUS_BLOCK_GROUP, 1, 2) = f.STATE_FIPS "
            "AND SUBSTRING(t.CENSUS_BLOCK_GROUP, 3, 3) = f.COUNTY_FIPS "
            "WHERE f.STATE = 'AL' AND f.COUNTY = 'Colbert County'"
        ),
    },
    {
        "question": "What is the total number of households receiving SNAP (Food Stamps) in Travis County, Texas in 2019?",
        "query_template": (
            'SELECT SUM(t."B22010e2") as snap_households '
            'FROM "{db}"."{schema}"."2019_CBG_B22" t '
            'JOIN "{db}"."{schema}"."2019_METADATA_CBG_FIPS_CODES" f '
            "ON SUBSTRING(t.CENSUS_BLOCK_GROUP, 1, 2) = f.STATE_FIPS "
            "AND SUBSTRING(t.CENSUS_BLOCK_GROUP, 3, 3) = f.COUNTY_FIPS "
            "WHERE f.STATE = 'TX' AND f.COUNTY = 'Travis County'"
        ),
    },
    {
        "question": "What percentage of workers commute to work by public transportation in Travis County, Texas in 2019?",
        "query_template": (
            'SELECT (SUM(t."B08301e10") / SUM(t."B08301e1")) * 100 as public_transit_pct '
            'FROM "{db}"."{schema}"."2019_CBG_B08" t '
            'JOIN "{db}"."{schema}"."2019_METADATA_CBG_FIPS_CODES" f '
            "ON SUBSTRING(t.CENSUS_BLOCK_GROUP, 1, 2) = f.STATE_FIPS "
            "AND SUBSTRING(t.CENSUS_BLOCK_GROUP, 3, 3) = f.COUNTY_FIPS "
            "WHERE f.STATE = 'TX' AND f.COUNTY = 'Travis County'"
        ),
    },
    {
        "question": "How many families have incomes below the poverty level in Autauga County, Alabama in 2019?",
        "query_template": (
            'SELECT SUM(t."B17010e2") as poverty_families '
            'FROM "{db}"."{schema}"."2019_CBG_B17" t '
            'JOIN "{db}"."{schema}"."2019_METADATA_CBG_FIPS_CODES" f '
            "ON SUBSTRING(t.CENSUS_BLOCK_GROUP, 1, 2) = f.STATE_FIPS "
            "AND SUBSTRING(t.CENSUS_BLOCK_GROUP, 3, 3) = f.COUNTY_FIPS "
            "WHERE f.STATE = 'AL' AND f.COUNTY = 'Autauga County'"
        ),
    },
    {
        "question": "What is the average median housing value in Autauga County, Alabama in 2019?",
        "query_template": (
            'SELECT AVG(t."B25077e1") as avg_median_housing_value '
            'FROM "{db}"."{schema}"."2019_CBG_B25" t '
            'JOIN "{db}"."{schema}"."2019_METADATA_CBG_FIPS_CODES" f '
            "ON SUBSTRING(t.CENSUS_BLOCK_GROUP, 1, 2) = f.STATE_FIPS "
            "AND SUBSTRING(t.CENSUS_BLOCK_GROUP, 3, 3) = f.COUNTY_FIPS "
            "WHERE f.STATE = 'AL' AND f.COUNTY = 'Autauga County'"
        ),
    },
]


def floatify(obj):
    """Recursively convert Decimals to floats/ints for JSON serialization."""
    if isinstance(obj, list):
        return [floatify(x) for x in obj]
    if isinstance(obj, tuple):
        return [floatify(x) for x in obj]
    if isinstance(obj, dict):
        return {k: floatify(v) for k, v in obj.items()}
    if isinstance(obj, Decimal):
        val = float(obj)
        return int(val) if val.is_integer() else val
    return obj


def main() -> None:
    """Execute queries and generate gold_standards.json."""
    logger.info("Connecting to Snowflake...")
    results = []

    with SnowflakeService() as service:
        db = service.database
        schema = service.schema_name
        logger.info("Using database=%s, schema=%s", db, schema)

        for case in TEST_CASES_TEMPLATES:
            query = case["query_template"].format(db=db, schema=schema)
            logger.info("Executing query for: %s", case["question"])
            columns, rows = service.execute_query(query)
            formatted_result = {
                "columns": columns,
                "rows": floatify(rows),
            }

            # Generate structured explanation based on results
            val = (
                formatted_result["rows"][0][0]
                if formatted_result["rows"] and formatted_result["rows"][0]
                else "N/A"
            )
            if "population" in case["question"].lower():
                explanation = f"The total population of Colbert County, Alabama in 2019 was {val}."
            elif "poverty" in case["question"].lower():
                explanation = f"There were {val} families below the poverty level in Autauga County, Alabama in 2019."
            elif "income" in case["question"].lower():
                explanation = f"The average median household income across block groups in Travis County, Texas in 2019 was ${float(val):,.2f}."
            elif "spanish" in case["question"].lower():
                explanation = f"There were {val} Spanish-speaking households in Colbert County, Alabama in 2019."
            elif "snap" in case["question"].lower():
                explanation = f"The total number of households receiving SNAP in Travis County, Texas in 2019 was {val}."
            elif "housing value" in case["question"].lower():
                explanation = f"The average median housing value in Autauga County, Alabama in 2019 was ${float(val):,.2f}."
            else:
                explanation = f"The percentage of workers commuting by public transportation in Travis County, Texas in 2019 was {float(val):.2f}%."

            results.append(
                {
                    "question": case["question"],
                    "query": query,
                    "result": formatted_result,
                    "explanation": explanation,
                }
            )

    GOLD_STANDARDS_PATH.parent.mkdir(parents=True, exist_ok=True)
    with GOLD_STANDARDS_PATH.open("w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    logger.info("Saved gold standards to %s", GOLD_STANDARDS_PATH)


if __name__ == "__main__":
    main()
