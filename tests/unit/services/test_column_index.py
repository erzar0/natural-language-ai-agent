"""Unit tests for the local Census column search index."""

from ai_agent.services.column_index import (
    _build_index,
    _to_snowflake_col,
    search_columns,
)


def test_to_snowflake_col_estimate() -> None:
    """JSON key with uppercase E becomes lowercase e."""
    assert _to_snowflake_col("B01001E1") == "B01001e1"


def test_to_snowflake_col_margin_of_error() -> None:
    """JSON key with uppercase M becomes lowercase m."""
    assert _to_snowflake_col("B01001M1") == "B01001m1"


def test_to_snowflake_col_c_prefix() -> None:
    """C-prefix table columns (household language) are converted correctly."""
    assert _to_snowflake_col("C16002E3") == "C16002e3"


def test_to_snowflake_col_passthrough() -> None:
    """Structural columns like CENSUS_BLOCK_GROUP pass through unchanged."""
    assert _to_snowflake_col("CENSUS_BLOCK_GROUP") == "CENSUS_BLOCK_GROUP"


def test_build_index_returns_entries() -> None:
    """Index for 2019 contains a non-trivial number of estimate columns."""
    index = _build_index(2019)
    assert len(index) > 1000


def test_build_index_estimate_only() -> None:
    """Index contains only estimate (e) columns, no margin-of-error (m)."""
    index = _build_index(2019)
    for entry in index:
        col = entry["column"]
        # Extract the type letter (letter immediately before the trailing digits)
        stripped = col.rstrip("0123456789")
        if len(stripped) > 1:  # skip CENSUS_BLOCK_GROUP etc.
            assert stripped[-1] == "e", f"Non-estimate column in index: {col}"


def test_build_index_has_required_keys() -> None:
    """Each index entry has the expected keys."""
    index = _build_index(2019)
    required = {"table", "column", "title", "description", "topics", "searchable"}
    for entry in index[:10]:
        assert required == required & set(entry.keys())


def test_build_index_b01001e1_present() -> None:
    """B01001e1 (total population) is in the 2020 index."""
    index = _build_index(2020)
    cols = {e["column"] for e in index}
    assert "B01001e1" in cols


def test_build_index_cached() -> None:
    """Calling _build_index twice returns the same object (lru_cache)."""
    a = _build_index(2019)
    b = _build_index(2019)
    assert a is b


def test_search_total_population_top_result() -> None:
    """The top result for 'total population' is the dedicated TOTAL POPULATION table."""
    results = search_columns(2020, "total population", limit=5)
    assert results, "Expected at least one result"
    # B01003e1 is the most specific "Total population > Total" match.
    assert results[0]["column"] == "B01003e1"


def test_search_total_population_includes_b01001e1() -> None:
    """B01001e1 (Sex By Age total) appears for 'total population' (ranks ~18th)."""
    results = search_columns(2020, "total population", limit=20)
    cols = [r["column"] for r in results]
    assert "B01001e1" in cols


def test_search_median_household_income() -> None:
    """B19013e1 appears in top results for 'median household income'."""
    results = search_columns(2019, "median household income", limit=5)
    cols = [r["column"] for r in results]
    assert "B19013e1" in cols


def test_search_spanish_households() -> None:
    """C16002e3 (Spanish-speaking households) appears for 'spanish households'."""
    results = search_columns(2019, "spanish households", limit=5)
    cols = [r["column"] for r in results]
    assert "C16002e3" in cols


def test_search_housing_value() -> None:
    """B25077e1 (median housing value) appears for 'median housing value'."""
    results = search_columns(2019, "median housing value", limit=5)
    cols = [r["column"] for r in results]
    assert "B25077e1" in cols


def test_search_no_results_for_unknown_term() -> None:
    """Unknown search term returns empty list."""
    results = search_columns(2019, "xyzzy_no_match_ever", limit=10)
    assert results == []


def test_search_respects_limit() -> None:
    """Results never exceed the requested limit."""
    results = search_columns(2019, "income", limit=7)
    assert len(results) <= 7


def test_search_results_sorted_by_score() -> None:
    """Higher-scoring results appear before lower-scoring ones."""
    results = search_columns(2019, "median household income households", limit=20)
    # Build scores manually to verify order
    terms = {"median", "household", "income", "households"}
    scores = [sum(1 for t in terms if t in r["searchable"]) for r in results]
    assert scores == sorted(scores, reverse=True)


def test_search_different_years_independent() -> None:
    """Searches for 2019 and 2020 return results from the correct year's tables."""
    r19 = search_columns(2019, "median household income", limit=3)
    r20 = search_columns(2020, "median household income", limit=3)
    for r in r19:
        assert r["table"].startswith("2019_")
    for r in r20:
        assert r["table"].startswith("2020_")
