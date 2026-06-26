"""Generate description files for Snowflake tables using metadata."""

import json
import logging
from pathlib import Path

from ai_agent.services.snowflake import SnowflakeConnection, SnowflakeService

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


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
                table_id = str(row_dict.get("table_id", "")).upper()
                if not table_id:
                    continue

                desc = build_field_description(row_dict)
                metadata_map[table_id] = {
                    "table_number": str(row_dict.get("table_number", "")),
                    "table_title": str(row_dict.get("table_title", "")),
                    "table_topics": str(row_dict.get("table_topics", "")),
                    "table_universe": str(row_dict.get("table_universe", "")),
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
        if col == "CENSUS_BLOCK_GROUP":
            cols_desc[col] = {
                "title": "Census Block Group",
                "description": (
                    "The unique 12-digit FIPS code for the Census Block Group."
                ),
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
                if "metadata" in table.name.lower():
                    continue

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
