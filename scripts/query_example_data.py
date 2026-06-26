"""Script to query 1 row from each Snowflake table and save as JSON."""

import json
import logging
from pathlib import Path

from ai_agent.services.snowflake import SnowflakeService

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def main() -> None:
    dest_dir = Path("example_data")
    dest_dir.mkdir(exist_ok=True)

    with SnowflakeService() as svc:
        logger.info("Discovering tables in database: %s", svc.database)
        all_tables_dict = svc.list_all_tables()

        db = svc.database
        if not db or db not in all_tables_dict:
            logger.error("Database %s not found in discovered tables", db)
            return

        schemas = all_tables_dict[db]
        for schema, tables in schemas.items():
            schema_dir = dest_dir / schema.lower()
            schema_dir.mkdir(exist_ok=True)

            for table in tables:
                logger.info("Querying table %s.%s...", schema, table.name)
                try:
                    columns, rows = svc.read_table(
                        table.name, database=db, schema=schema, limit=1
                    )

                    record = {}
                    if rows:
                        # map row values to column names
                        record = dict(zip(columns, rows[0], strict=False))
                    else:
                        # If no rows, save columns with None values
                        record = dict.fromkeys(columns, None)

                    out_file = schema_dir / f"{table.name.lower()}.json"
                    with out_file.open("w") as f:
                        json.dump(record, f, indent=2, default=str)
                    logger.info("Saved to %s", out_file)
                except Exception as e:
                    logger.error("Failed to query %s.%s: %s", schema, table.name, e)


if __name__ == "__main__":
    main()
