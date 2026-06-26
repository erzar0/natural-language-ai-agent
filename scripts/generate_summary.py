"""Generate a summary document of all tables based on JSON descriptions."""

import json
import logging
from pathlib import Path

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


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


def main() -> None:
    desc_dir = Path("example_data/descriptions/json")
    out_file = Path("example_data/tables_summary.md")

    json_files = sorted(desc_dir.glob("*.json"))

    tables_by_year = {}

    for jf in json_files:
        try:
            with jf.open("r") as f:
                data = json.load(f)

            table_name = data.get("table_name", "")
            title = data.get("table_title", "")
            universe = data.get("table_universe", "")
            topics = data.get("table_topics", "")

            # Extract year prefix
            parts = table_name.split("_")
            year = parts[0] if parts else "Unknown"

            if year not in tables_by_year:
                tables_by_year[year] = []

            tables_by_year[year].append(
                {
                    "name": table_name,
                    "title": title,
                    "universe": universe,
                    "topics": topics,
                    "cols_count": str(len(data.get("columns", {}))),
                }
            )
        except Exception as e:
            logger.error("Error parsing %s: %s", jf, e)

    with out_file.open("w") as f:
        f.write("# SafeGraph Open Census Data Table Index\n\n")
        f.write(
            "This index compiles all discovered tables, "
            "including their titles, universes, topics, and column counts.\n\n"
        )

        headers = ["Table Name", "Title", "Universe", "Topics", "Column Count"]

        for year in sorted(tables_by_year.keys()):
            f.write(f"## {year} Dataset Tables\n\n")
            table_rows = []
            for item in tables_by_year[year]:
                table_rows.append(
                    [
                        f"`{item['name']}`",
                        item["title"],
                        item["universe"],
                        item["topics"],
                        item["cols_count"],
                    ]
                )
            justified_table = format_justified_markdown_table(headers, table_rows)
            f.write(justified_table)
            f.write("\n")


if __name__ == "__main__":
    main()
