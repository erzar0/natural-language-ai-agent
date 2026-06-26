"""Generate a summary document of all tables based on JSON descriptions."""

import json
import logging
from pathlib import Path

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def main() -> None:
    desc_dir = Path("example_data/descriptions")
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
                    "cols_count": len(data.get("columns", {})),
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

        for year in sorted(tables_by_year.keys()):
            f.write(f"## {year} Dataset Tables\n\n")
            f.write("| Table Name | Title | Universe | Topics | Column Count |\n")
            f.write("| --- | --- | --- | --- | --- |\n")

            for item in tables_by_year[year]:
                f.write(
                    f"| `{item['name']}` | {item['title']} | "
                    f"{item['universe']} | {item['topics']} | {item['cols_count']} |\n"
                )
            f.write("\n")


if __name__ == "__main__":
    main()
