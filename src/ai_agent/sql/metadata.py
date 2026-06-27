"""Metadata look-up queries for Census ACS data.

These queries target the metadata tables that describe field codes,
FIPS geography, and table catalogue information stored in Snowflake.
"""


def search_column_descriptions(
    database: str | None,
    schema: str | None,
    year: int,
    search_term: str,
    limit: int = 20,
) -> str:
    """Return a SELECT that searches Census field descriptions by keyword.

    Searches TABLE_TITLE, FIELD_LEVEL_2 and FIELD_LEVEL_3 columns with a
    case-insensitive LIKE predicate.

    Args:
        database: Snowflake database name.
        schema: Snowflake schema name.
        year: ACS vintage year (e.g. 2019).
        search_term: Keyword to match (e.g. 'poverty', 'income').
        limit: Maximum number of rows to return.
    """
    table = f"{year}_METADATA_CBG_FIELD_DESCRIPTIONS"
    return f"""
    SELECT
        TABLE_ID,
        TABLE_TITLE,
        FIELD_LEVEL_1,
        FIELD_LEVEL_2,
        FIELD_LEVEL_3,
        FIELD_LEVEL_4
    FROM "{database}"."{schema}"."{table}"
    WHERE LOWER(TABLE_TITLE) LIKE LOWER('%{search_term}%')
       OR LOWER(FIELD_LEVEL_2) LIKE LOWER('%{search_term}%')
       OR LOWER(FIELD_LEVEL_3) LIKE LOWER('%{search_term}%')
    LIMIT {limit}
    """


def search_fips_codes(
    database: str | None,
    schema: str | None,
    year: int,
    location: str,
    limit: int = 20,
) -> str:
    """Return a SELECT that looks up FIPS codes for a location name.

    Matches on both STATE and COUNTY columns with a case-insensitive LIKE
    predicate so partial names (e.g. 'Alabama', 'Colbert') work correctly.

    Args:
        database: Snowflake database name.
        schema: Snowflake schema name.
        year: ACS vintage year (e.g. 2019).
        location: Partial state or county name.
        limit: Maximum number of rows to return.
    """
    table = f"{year}_METADATA_CBG_FIPS_CODES"
    return f"""
    SELECT STATE, STATE_FIPS, COUNTY_FIPS, COUNTY
    FROM "{database}"."{schema}"."{table}"
    WHERE LOWER(STATE)  LIKE LOWER('%{location}%')
       OR LOWER(COUNTY) LIKE LOWER('%{location}%')
    LIMIT {limit}
    """
