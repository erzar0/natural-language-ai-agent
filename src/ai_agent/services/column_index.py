"""Hybrid BM25 + embedding search index over Census ACS column descriptions.

Startup flow
------------
1. ``_build_index(year)``  — loads all ``{year}_cbg_*.json`` files into a flat
   list of estimate-column dicts (LRU-cached per year).
2. ``_build_bm25(year)``   — tokenises the searchable text and fits a BM25Okapi
   index (LRU-cached per year).
3. ``_load_embeddings(year)`` — loads ``docs/embeddings/{year}_embeddings.npy``
   if it exists (pre-built by ``scripts/build_embeddings.py``).

Search
------
``search_columns`` combines both signals::

    final = BM25_WEIGHT * bm25_normalised + VEC_WEIGHT * cosine_similarity

When the embedding file is missing or ``sentence-transformers`` is not installed,
the function falls back gracefully to BM25-only scoring.

Embeddings
----------
Corpus embeddings are pre-computed offline using
``Snowflake/snowflake-arctic-embed-l-v2.0`` and cached to
``docs/embeddings/{year}_embeddings.npy``.  Run
``uv run python scripts/build_embeddings.py`` once after cloning.
"""

from __future__ import annotations

import logging
import pathlib
import re
from functools import lru_cache

import numpy as np
from rank_bm25 import BM25Okapi

from ai_agent.config import Constants

try:
    import orjson

    def _load_json(path: pathlib.Path) -> dict:
        return orjson.loads(path.read_bytes())
except ImportError:
    import json

    def _load_json(path: pathlib.Path) -> dict:
        return json.loads(path.read_text())


logger = logging.getLogger(__name__)

_ESTIMATE_RE = re.compile(r"^([A-Z][0-9]+)(E)([0-9]+)$")

# Lazily loaded sentence-transformers model (None if package not installed).
_st_model = None


def _get_st_model():
    global _st_model  # noqa: PLW0603
    if _st_model is None:
        try:
            from sentence_transformers import SentenceTransformer  # noqa: PLC0415

            _st_model = SentenceTransformer(Constants.EMBED_MODEL)
            logger.info("Loaded sentence-transformers model %s", Constants.EMBED_MODEL)
        except ImportError:
            logger.warning(
                "sentence-transformers not installed — vector search disabled. "
                "Install it (dev dep) or run scripts/build_embeddings.py."
            )
    return _st_model


def _to_snowflake_col(json_key: str) -> str:
    """``B01001E1`` → ``B01001e1`` (uppercase type indicator → lowercase)."""
    return re.sub(
        r"([A-Z][0-9]+)([EM])([0-9]+)",
        lambda m: m.group(1) + m.group(2).lower() + m.group(3),
        json_key,
    )


@lru_cache(maxsize=4)
def _build_index(year: int) -> list[dict]:
    """Load all CBG JSON files for *year* into a flat list of estimate columns."""
    files = sorted(Constants.JSON_DESCRIPTIONS_DIR.glob(f"{year}_cbg_*.json"))
    if not files:
        logger.warning(
            "No CBG JSON files found for year %d in %s",
            year,
            Constants.JSON_DESCRIPTIONS_DIR,
        )
        return []

    index: list[dict] = []
    for path in files:
        try:
            data = _load_json(path)
        except Exception:
            logger.warning("Failed to load %s", path, exc_info=True)
            continue

        table_name: str = data.get("table_name", "")
        for json_key, meta in data.get("columns", {}).items():
            if not _ESTIMATE_RE.match(json_key):
                continue

            title = meta.get("title", "")
            description = meta.get("description", "")
            topics = meta.get("topics", "")
            searchable = " ".join([title, description, topics]).lower()

            index.append(
                {
                    "table": table_name,
                    "column": _to_snowflake_col(json_key),
                    "title": title,
                    "description": description,
                    "topics": topics,
                    "searchable": searchable,
                }
            )

    logger.info("Column index built for year %d: %d estimate columns", year, len(index))
    return index


@lru_cache(maxsize=4)
def _build_bm25(year: int) -> BM25Okapi:
    """Fit a BM25Okapi index over the searchable text for *year*."""
    index = _build_index(year)
    tokenized = [entry["searchable"].split() for entry in index]
    bm25 = BM25Okapi(tokenized)
    logger.info("BM25 index built for year %d", year)
    return bm25


@lru_cache(maxsize=4)
def _load_embeddings(year: int) -> np.ndarray | None:
    """Load pre-computed corpus embeddings from disk, or return None."""
    cache_file = Constants.EMBEDDINGS_DIR / f"{year}_embeddings.npy"
    if not cache_file.exists():
        logger.warning(
            "No embedding cache for year %d. "
            "Run: uv run python scripts/build_embeddings.py",
            year,
        )
        return None
    embeddings = np.load(str(cache_file))
    logger.info(
        "Loaded embeddings for year %d from %s (%d vectors)",
        year,
        cache_file,
        len(embeddings),
    )
    return embeddings


def search_columns(
    year: int, query: str, limit: int = Constants.COLUMN_SEARCH_LIMIT
) -> list[dict]:
    """Hybrid BM25 + semantic search over Census column descriptions.

    Combines BM25 (exact-term recall) with Arctic-embed cosine similarity
    (semantic recall).  Falls back to BM25-only when embeddings are unavailable
    or ``sentence-transformers`` is not installed.

    Args:
        year:   ACS vintage year (2019 or 2020).
        query:  Free-text search string (e.g. ``"median household income"``).
        limit:  Maximum number of results to return.

    Returns:
        List of column dicts (``table``, ``column``, ``description``, ``topics``),
        ranked by hybrid score descending.
    """
    index = _build_index(year)
    if not index or not query.strip():
        return []

    bm25 = _build_bm25(year)
    tokens = query.lower().split()
    bm25_raw = np.array(bm25.get_scores(tokens), dtype=np.float32)
    bm25_max = bm25_raw.max()
    bm25_norm = bm25_raw / bm25_max if bm25_max > 0 else bm25_raw

    vec_scores = None
    corpus_embeddings = _load_embeddings(year)
    if corpus_embeddings is not None:
        model = _get_st_model()
        if model is not None:
            try:
                q_vec = model.encode(
                    [query], prompt_name="query", normalize_embeddings=True
                )[0]
                q_vec = q_vec.astype(np.float32)  # pyrefly: ignore
                # Cosine similarity — the corpus is already normalised.
                vec_scores = corpus_embeddings @ q_vec
            except Exception:
                logger.warning(
                    "Query embedding failed; falling back to BM25 only",
                    exc_info=True,
                )

    if vec_scores is not None:
        final_scores = (
            Constants.BM25_WEIGHT * bm25_norm + Constants.VEC_WEIGHT * vec_scores
        )
    else:
        final_scores = bm25_norm

    # BM25 gates recall — only rerank entries that have at least one keyword match.
    # This ensures nonsense queries return empty rather than pure-vector noise.
    bm25_hits = np.where(bm25_norm > 0)[0]
    if len(bm25_hits) == 0:
        return []

    scores = final_scores[bm25_hits]
    order = np.argsort(scores)[::-1][:limit]
    return [index[int(bm25_hits[i])] for i in order]


def warm_up(years: list[int] | None = None) -> None:
    """Pre-build BM25 caches and load embedding files for the given years.

    Called at app startup so the first search is fast.

    Args:
        years: List of ACS years to warm.  Defaults to ``Constants.ACS_YEARS``.
    """
    for year in years or Constants.ACS_YEARS:
        _build_index(year)
        _build_bm25(year)
        _load_embeddings(year)
