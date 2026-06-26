"""Query Snowflake to answer sample questions and output as JSON."""

import json
import logging
from pathlib import Path

from ai_agent.services.snowflake import SnowflakeService

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def run_race_query(svc: SnowflakeService) -> dict[str, object]:
    """Execute query for Question 9 (2020 Race population distribution)."""
    cur = svc._cursor()
    cur.execute(
        "SELECT "
        "    SUM(P0010001) as total, "
        "    SUM(P0010003) as white, "
        "    SUM(P0010004) as black, "
        "    SUM(P0010005) as native_american, "
        "    SUM(P0010006) as asian, "
        "    SUM(P0010007) as pacific_islander, "
        "    SUM(P0010008) as other_race, "
        "    SUM(P0010009) as two_or_more "
        'FROM "US_OPEN_CENSUS_DATA__NEIGHBORHOOD_INSIGHTS__FREE_DATASET"'
        '."PUBLIC"."2020_REDISTRICTING_CBG_DATA"'
    )
    row = cur.fetchone()
    cur.close()

    if not row:
        return {}

    total = int(row[0] or 1)
    return {
        "total_population": int(row[0] or 0),
        "race_percentages": {
            "White alone": round((int(row[1] or 0) / total) * 100, 2),
            "Black alone": round((int(row[2] or 0) / total) * 100, 2),
            "American Indian alone": round((int(row[3] or 0) / total) * 100, 2),
            "Asian alone": round((int(row[4] or 0) / total) * 100, 2),
            "Pacific Islander alone": round((int(row[5] or 0) / total) * 100, 2),
            "Some Other Race alone": round((int(row[6] or 0) / total) * 100, 2),
            "Two or More Races": round((int(row[7] or 0) / total) * 100, 2),
        },
    }


def run_snap_poverty_query(svc: SnowflakeService) -> dict[str, object]:
    """Execute query for Question 3 (SNAP receipt by poverty status)."""
    cur = svc._cursor()
    cur.execute(
        "SELECT "
        "    SUM(B22003E1) as total_households, "
        "    SUM(B22003E2) as snap_total, "
        "    SUM(B22003E3) as snap_below_poverty, "
        "    SUM(B22003E4) as snap_above_poverty "
        'FROM "US_OPEN_CENSUS_DATA__NEIGHBORHOOD_INSIGHTS__FREE_DATASET"'
        '."PUBLIC"."2019_CBG_B22"'
    )
    row = cur.fetchone()
    cur.close()

    if not row:
        return {}

    snap_total = int(row[1] or 1)
    return {
        "total_households": int(row[0] or 0),
        "total_snap_households": snap_total,
        "snap_household_poverty_distribution": {
            "Below Poverty Level": round((int(row[2] or 0) / snap_total) * 100, 2),
            "At or Above Poverty Level": round(
                (int(row[3] or 0) / snap_total) * 100, 2
            ),
        },
    }


def run_internet_income_query(svc: SnowflakeService) -> dict[str, object]:
    """Execute query for Question 1 (Broadband access by income level)."""
    cur = svc._cursor()
    cur.execute(
        "SELECT "
        "    SUM(B28004E2) as low_income_total, "
        "    SUM(B28004E4) as low_income_broadband, "
        "    SUM(B28004E22) as high_income_total, "
        "    SUM(B28004E24) as high_income_broadband "
        'FROM "US_OPEN_CENSUS_DATA__NEIGHBORHOOD_INSIGHTS__FREE_DATASET"'
        '."PUBLIC"."2019_CBG_B28"'
    )
    row = cur.fetchone()
    cur.close()

    if not row:
        return {}

    low_total = int(row[0] or 1)
    high_total = int(row[2] or 1)

    return {
        "low_income_less_than_10k": {
            "total_households": low_total,
            "broadband_subscription_rate": round(
                (int(row[1] or 0) / low_total) * 100, 2
            ),
        },
        "high_income_greater_than_75k": {
            "total_households": high_total,
            "broadband_subscription_rate": round(
                (int(row[3] or 0) / high_total) * 100, 2
            ),
        },
    }


def main() -> None:
    logger.info("Connecting to Snowflake to fetch analytical answers...")

    with SnowflakeService() as svc:
        race_data = run_race_query(svc)
        snap_data = run_snap_poverty_query(svc)
        internet_data = run_internet_income_query(svc)

    questions = [
        {
            "id": 1,
            "question": (
                "Does a higher household income correlate with higher rates of "
                "broadband internet access at the Census Block Group level?"
            ),
            "tables_used": ["2019_CBG_B28"],
            "result_type": "calculated_statistics",
            "answer": {
                "description": (
                    "Comparing broadband rates between the lowest income bracket "
                    "(<$10k) and the highest income bracket ($75k+)."
                ),
                "data": internet_data,
            },
        },
        {
            "id": 2,
            "question": (
                "What is the relationship between the share of workers using "
                "public transit versus driving alone, and their average commute times?"
            ),
            "tables_used": ["2019_CBG_B08"],
            "result_type": "methodology_description",
            "answer": {
                "description": (
                    "Can be answered by joining travel time cohorts (e.g. B08134E2 "
                    "for public transit commuters) and computing weighted average "
                    "commute durations relative to total commuters."
                )
            },
        },
        {
            "id": 3,
            "question": (
                "What proportion of households receiving SNAP (Food Stamps) "
                "live below the federal poverty line?"
            ),
            "tables_used": ["2019_CBG_B22"],
            "result_type": "calculated_statistics",
            "answer": {
                "description": (
                    "Analyzing households receiving food assistance (SNAP) "
                    "partitioned by poverty threshold status."
                ),
                "data": snap_data,
            },
        },
        {
            "id": 4,
            "question": (
                "In neighborhoods with high college degree attainment, how does "
                "the labor force unemployment rate compare to "
                "low-attainment neighborhoods?"
            ),
            "tables_used": ["2019_CBG_B15", "2019_CBG_B23"],
            "result_type": "methodology_description",
            "answer": {
                "description": (
                    "Calculate the percentage of population 25+ with Bachelor's "
                    "degree or higher (B15003E22-E25 / B15003E1), then correlate "
                    "with the unemployment rate (B23025E5 / B23025E2)."
                )
            },
        },
        {
            "id": 5,
            "question": (
                "Which Census Block Groups have more than 20% of households speaking "
                "a language other than English and categorized as 'limited English'?"
            ),
            "tables_used": ["2019_CBG_C16"],
            "result_type": "methodology_description",
            "answer": {
                "description": (
                    "Select block groups where the sum of limited English speaking "
                    "households (e.g. C16002E4, C16002E7, C16002E10, C16002E13) "
                    "divided by total households (C16002E1) is greater than 0.20."
                )
            },
        },
        {
            "id": 6,
            "question": (
                "How does health insurance coverage (public vs. private vs. uninsured) "
                "compare between children and seniors across different income levels?"
            ),
            "tables_used": ["2019_CBG_B27", "2019_CBG_B19"],
            "result_type": "methodology_description",
            "answer": {
                "description": (
                    "Utilize B27010 to fetch coverage status for cohorts under 19 "
                    "years and 65+ years, then group/filter by B19001 income bins."
                )
            },
        },
        {
            "id": 7,
            "question": (
                "Is there a spatial correlation between neighborhoods with high "
                "single-parent households and high rates of child poverty?"
            ),
            "tables_used": ["2019_CBG_B09", "2019_CBG_B11", "2019_CBG_B17"],
            "result_type": "methodology_description",
            "answer": {
                "description": (
                    "Calculate the percentage of children in single-parent families "
                    "(B09002E15, B09002E20) and run a spatial correlation against "
                    "the percentage of families below poverty level (B17010E2)."
                )
            },
        },
        {
            "id": 8,
            "question": (
                "Do neighborhoods experiencing high geographical inflows "
                "(moved in past year) show higher housing values or rental prices?"
            ),
            "tables_used": ["2019_CBG_B07", "2019_CBG_B25"],
            "result_type": "methodology_description",
            "answer": {
                "description": (
                    "Query the proportion of new residents (B07001E3 / B07001E1) "
                    "and evaluate their correlation with median housing values "
                    "(B25077E1) and median contract rents (B25058E1)."
                )
            },
        },
        {
            "id": 9,
            "question": (
                "What is the racial distribution across the United States according "
                "to the 2020 Decennial Census Redistricting dataset?"
            ),
            "tables_used": ["2020_REDISTRICTING_CBG_DATA"],
            "result_type": "calculated_statistics",
            "answer": {
                "description": (
                    "Aggregated totals of the P1 summary table representing national "
                    "demographic percentages."
                ),
                "data": race_data,
            },
        },
        {
            "id": 10,
            "question": (
                "What percentage of workers commute to jobs located outside "
                "their county of residence?"
            ),
            "tables_used": ["2019_CBG_B08"],
            "result_type": "methodology_description",
            "answer": {
                "description": (
                    "Evaluate out-of-county commute rates by dividing workers working "
                    "outside county of residence (B08007E3 + B08007E10) by the total "
                    "workers count (B08007E1)."
                )
            },
        },
    ]

    out_file = Path("example_data/analytical_questions.json")
    with out_file.open("w") as f:
        json.dump(questions, f, indent=2)
    logger.info("Saved questions and answers to %s", out_file)


if __name__ == "__main__":
    main()
