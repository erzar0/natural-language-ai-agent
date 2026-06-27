"""Generate description files for Snowflake tables using metadata."""

import json
import logging
from pathlib import Path

from ai_agent.services.snowflake import SnowflakeConnection, SnowflakeService

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Dictionary of standard metadata, geographic, and pattern columns
METADATA_COLUMN_DESCRIPTIONS = {
    # 2019_metadata_cbg_field_descriptions / 2020_metadata_cbg_field_descriptions
    "TABLE_ID": {
        "title": "Table ID",
        "description": (
            "Unique identifier for the demographic variable/field (e.g., B01001e1)."
        ),
    },
    "TABLE_NUMBER": {
        "title": "Table Number",
        "description": "Code representing the parent table group (e.g., B01001).",
    },
    "TABLE_TITLE": {
        "title": "Table Title",
        "description": "Descriptive title of the parent table (e.g., Sex By Age).",
    },
    "TABLE_TOPICS": {
        "title": "Table Topics",
        "description": "Categorized topic of the table (e.g., Age and Sex).",
    },
    "TABLE_UNIVERSE": {
        "title": "Table Universe",
        "description": (
            "The population universe from which the sample is drawn "
            "(e.g., Total population)."
        ),
    },
    "FIELD_LEVEL_1": {
        "title": "Field Level 1",
        "description": "Top-level categorization of the field (typically 'Estimate').",
    },
    "FIELD_LEVEL_2": {
        "title": "Field Level 2",
        "description": "Hierarchy level 2 description.",
    },
    "FIELD_LEVEL_3": {
        "title": "Field Level 3",
        "description": "Hierarchy level 3 description.",
    },
    "FIELD_LEVEL_4": {
        "title": "Field Level 4",
        "description": "Hierarchy level 4 description.",
    },
    "FIELD_LEVEL_5": {
        "title": "Field Level 5",
        "description": "Hierarchy level 5 description.",
    },
    "FIELD_LEVEL_6": {
        "title": "Field Level 6",
        "description": "Hierarchy level 6 description.",
    },
    "FIELD_LEVEL_7": {
        "title": "Field Level 7",
        "description": "Hierarchy level 7 description.",
    },
    "FIELD_LEVEL_8": {
        "title": "Field Level 8",
        "description": "Hierarchy level 8 description.",
    },
    "FIELD_LEVEL_9": {
        "title": "Field Level 9",
        "description": "Hierarchy level 9 description.",
    },
    "FIELD_LEVEL_10": {
        "title": "Field Level 10",
        "description": "Hierarchy level 10 description.",
    },
    # For FIPS Codes
    "STATE": {
        "title": "State Abbreviation",
        "description": "State Abbreviation.",
    },
    "STATE_FIPS": {
        "title": "State FIPS Code",
        "description": (
            "The state FIPS code that maps to the first 2 digits of a CBG."
        ),
    },
    "COUNTY_FIPS": {
        "title": "County FIPS Code",
        "description": "The county FIPS code that maps to the 3rd-5th digits of a CBG.",
    },
    "COUNTY": {
        "title": "County Name",
        "description": "County Name.",
    },
    "CLASS_CODE": {
        "title": "Class Code",
        "description": (
            "Geographic Class Code representing types of geographies per Census documentation."
        ),
    },
    # For Geographic Data
    "CENSUS_BLOCK_GROUP": {
        "title": "Census Block Group",
        "description": "The unique 12-digit FIPS code for the Census Block Group.",
    },
    "AMOUNT_LAND": {
        "title": "Land Area",
        "description": "The amount of land in the Census Block Group in square meters.",
    },
    "AMOUNT_WATER": {
        "title": "Water Area",
        "description": "The amount of water in the Census Block Group in square meters.",
    },
    "LATITUDE": {
        "title": "Latitude",
        "description": "The interpolated center latitude coordinate of the Census Block Group.",
    },
    "LONGITUDE": {
        "title": "Longitude",
        "description": "The interpolated center longitude coordinate of the Census Block Group.",
    },
    "GEOMETRY": {
        "title": "Geometry Polygon",
        "description": (
            "The polygon boundary representing the census block group spatial area."
        ),
    },
    "GEOMETRY_WKT": {
        "title": "Geometry Well-Known Text",
        "description": "Well-Known Text (WKT) representation of the spatial boundary.",
    },
    # For redistricting metadata
    "FIELD_NAME": {
        "title": "Field Name",
        "description": "Descriptive name/label of the redistricting column.",
    },
    "COLUMN_ID": {
        "title": "Column ID",
        "description": (
            "Code representing the redistricting column in the data table "
            "(e.g., P0010001)."
        ),
    },
    "COLUMN_TOPIC": {
        "title": "Column Topic",
        "description": "Topic or category for the redistricting column.",
    },
    "COLUMN_UNIVERSE": {
        "title": "Column Universe",
        "description": "The population universe for the redistricting column.",
    },
    # Patterns columns
    "DATE_RANGE_START": {
        "title": "Start Date",
        "description": "Start timestamp of the observation range.",
    },
    "DATE_RANGE_END": {
        "title": "End Date",
        "description": "End timestamp of the observation range.",
    },
    "RAW_VISIT_COUNT": {
        "title": "Raw Visit Count",
        "description": "Total number of visits observed during the time range.",
    },
    "RAW_VISITOR_COUNT": {
        "title": "Raw Visitor Count",
        "description": "Number of unique visitors observed during the time range.",
    },
    "VISITOR_HOME_CBGS": {
        "title": "Visitor Home CBGs",
        "description": "JSON map indicating the home census block groups of visitors.",
    },
    "VISITOR_WORK_CBGS": {
        "title": "Visitor Work CBGs",
        "description": "JSON map indicating the work census block groups of visitors.",
    },
    "DISTANCE_FROM_HOME": {
        "title": "Distance From Home",
        "description": "Median distance from home traveled by visitors (in meters).",
    },
    "RELATED_SAME_DAY_BRAND": {
        "title": "Related Same Day Brand",
        "description": "Brands visited on the same day as visiting this block group.",
    },
    "RELATED_SAME_MONTH_BRAND": {
        "title": "Related Same Month Brand",
        "description": (
            "Brands visited within the same month as visiting this block group."
        ),
    },
    "TOP_BRANDS": {
        "title": "Top Brands",
        "description": "Top brands most frequently visited by visitors.",
    },
    "POPULARITY_BY_HOUR": {
        "title": "Popularity By Hour",
        "description": "Array containing relative popularity counts per hour of day.",
    },
    "POPULARITY_BY_DAY": {
        "title": "Popularity By Day",
        "description": (
            "JSON map containing relative popularity counts per day of week."
        ),
    },
}


def clean_metadata_key(key: str) -> str:
    """Normalize metadata keys to handle minor typos/differences."""
    key_lower = key.lower()
    if "field_levell_9" in key_lower:
        return "field_level_9"
    return key_lower


def build_field_description(row_dict: dict[str, object]) -> str:
    """Build a unified description string from field levels."""
    levels = []
    for i in range(1, 11):
        val = None
        for k, v in row_dict.items():
            norm_k = clean_metadata_key(k)
            if norm_k == f"field_level_{i}":
                val = v
                break
        if val:
            levels.append(str(val).strip())
    return " > ".join(levels)


def load_metadata_map(svc: SnowflakeService, db: str) -> dict[str, dict[str, str]]:
    """Fetch metadata from the field descriptions tables."""
    metadata_map: dict[str, dict[str, str]] = {}
    metadata_tables = [
        "2019_METADATA_CBG_FIELD_DESCRIPTIONS",
        "2020_METADATA_CBG_FIELD_DESCRIPTIONS",
        "2020_REDISTRICTING_METADATA_CBG_FIELD_DESCRIPTIONS",
    ]

    for meta_table in metadata_tables:
        logger.info("Reading metadata from %s...", meta_table)
        try:
            cur = svc._cursor()
            cur.execute(f'SELECT * FROM "{db}"."{svc.schema_name}"."{meta_table}"')
            rows = cur.fetchall()
            col_names = [col[0].lower() for col in (cur.description or [])]

            for row in rows:
                row_dict = dict(zip(col_names, row, strict=False))
                table_id = str(
                    row_dict.get("table_id") or row_dict.get("column_id") or ""
                ).upper()
                if not table_id:
                    continue

                table_title = str(
                    row_dict.get("table_title") or row_dict.get("field_name") or ""
                )
                table_topics = str(
                    row_dict.get("table_topics") or row_dict.get("column_topic") or ""
                )
                table_universe = str(
                    row_dict.get("table_universe")
                    or row_dict.get("column_universe")
                    or ""
                )

                desc = build_field_description(row_dict)
                if not desc:
                    desc = table_title

                metadata_map[table_id] = {
                    "table_number": str(row_dict.get("table_number", "")),
                    "table_title": table_title,
                    "table_topics": table_topics,
                    "table_universe": table_universe,
                    "description": desc,
                }
            cur.close()
        except Exception as e:
            logger.warning("Could not read metadata table %s: %s", meta_table, e)

    return metadata_map


def query_table_columns(
    conn: SnowflakeConnection, db: str, schema: str, table_name: str
) -> list[str]:
    """Execute a light query to fetch column names for a table."""
    cur = conn.cursor()
    try:
        cur.execute(f'SELECT * FROM "{db}"."{schema}"."{table_name}" LIMIT 1')
        return [col[0].upper() for col in (cur.description or [])]
    finally:
        cur.close()


def format_justified_markdown_table(headers: list[str], rows: list[list[str]]) -> str:
    """Format a Markdown table with vertically aligned pipes (justified)."""
    col_count = len(headers)
    col_widths = [len(h) for h in headers]

    for row in rows:
        for i in range(col_count):
            if i < len(row):
                col_widths[i] = max(col_widths[i], len(row[i]))

    lines = []
    # Header
    header_line = (
        "| "
        + " | ".join(headers[i].ljust(col_widths[i]) for i in range(col_count))
        + " |"
    )
    lines.append(header_line)

    # Separator
    sep_line = "| " + " | ".join("-" * col_widths[i] for i in range(col_count)) + " |"
    lines.append(sep_line)

    # Rows
    for row in rows:
        row_line = (
            "| "
            + " | ".join(
                row[i].ljust(col_widths[i]) if i < len(row) else "".ljust(col_widths[i])
                for i in range(col_count)
            )
            + " |"
        )
        lines.append(row_line)

    return "\n".join(lines) + "\n"


def describe_table(
    svc: SnowflakeService,
    schema: str,
    table_name: str,
    metadata_map: dict[str, dict[str, str]],
    dest_dir: Path,
) -> None:
    """Document a single Snowflake table to MD and JSON formats."""
    db = svc.database or ""
    columns = query_table_columns(svc.connect(), db, schema, table_name)

    cols_desc = {}
    table_title = ""
    table_universe = ""
    table_topics = ""

    for col in columns:
        col_clean = col.upper()
        if col_clean == "FIELD_LEVELL_9":
            col_clean = "FIELD_LEVEL_9"

        if col_clean in METADATA_COLUMN_DESCRIPTIONS:
            cols_desc[col] = {
                "title": METADATA_COLUMN_DESCRIPTIONS[col_clean]["title"],
                "description": METADATA_COLUMN_DESCRIPTIONS[col_clean]["description"],
            }
            continue

        meta = metadata_map.get(col)
        if meta:
            cols_desc[col] = {
                "title": meta["table_title"],
                "description": meta["description"],
                "universe": meta["table_universe"],
                "topics": meta["table_topics"],
            }
            if not table_title:
                table_title = meta["table_title"]
            if not table_universe:
                table_universe = meta["table_universe"]
            if not table_topics:
                table_topics = meta["table_topics"]
        else:
            cols_desc[col] = {
                "title": col,
                "description": "No description available.",
            }

    if not table_title:
        table_title = table_name.replace("_", " ").title()

    json_data = {
        "database": db,
        "schema": schema,
        "table_name": table_name,
        "table_title": table_title,
        "table_universe": table_universe,
        "table_topics": table_topics,
        "columns": cols_desc,
    }

    json_dir = dest_dir / "json"
    json_dir.mkdir(parents=True, exist_ok=True)
    json_file = json_dir / f"{table_name.lower()}.json"
    with json_file.open("w") as f:
        json.dump(json_data, f, indent=2)

    md_dir = dest_dir / "markdown"
    md_dir.mkdir(parents=True, exist_ok=True)
    md_file = md_dir / f"{table_name.lower()}.md"

    # Prepare rows for justified markdown table
    headers = ["Column Name", "Field Title", "Description"]
    table_rows = []
    for col, info in cols_desc.items():
        table_rows.append([f"`{col}`", info["title"], info["description"]])

    justified_table = format_justified_markdown_table(headers, table_rows)

    with md_file.open("w") as f:
        f.write(f"# Table: {table_name}\n\n")
        f.write(f"- **Title**: {table_title}\n")
        f.write(f"- **Database**: {db}\n")
        f.write(f"- **Schema**: {schema}\n")
        if table_universe:
            f.write(f"- **Universe**: {table_universe}\n")
        if table_topics:
            f.write(f"- **Topics**: {table_topics}\n")
        f.write("\n## Columns & Fields\n\n")
        f.write(justified_table)


def main() -> None:
    dest_dir = Path("example_data/descriptions")
    dest_dir.mkdir(parents=True, exist_ok=True)

    with SnowflakeService() as svc:
        db = svc.database
        if not db:
            logger.error("No database configured")
            return

        metadata_map = load_metadata_map(svc, db)

        logger.info("Discovering tables...")
        all_tables_dict = svc.list_all_tables()
        if db not in all_tables_dict:
            logger.error("Database %s not found in discovered tables", db)
            return

        schemas = all_tables_dict[db]
        for schema, tables in schemas.items():
            for table in tables:
                logger.info("Describing table %s.%s...", schema, table.name)
                try:
                    describe_table(svc, schema, table.name, metadata_map, dest_dir)
                    logger.info("Saved description files for %s", table.name)
                except Exception as e:
                    logger.error(
                        "Failed to generate descriptions for %s.%s: %s",
                        schema,
                        table.name,
                        e,
                    )


if __name__ == "__main__":
    main()
