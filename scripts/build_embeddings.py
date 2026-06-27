#!/usr/bin/env python
"""Pre-compute and cache corpus embeddings for Census ACS column descriptions.

Uses ``Snowflake/snowflake-arctic-embed-l-v2.0`` (local, no API key needed).
Results are saved to ``docs/embeddings/{year}_embeddings.npy`` and loaded at
runtime by ``column_index.py`` without importing sentence-transformers.

Run once after cloning or after updating the JSON description files:

    uv run python scripts/build_embeddings.py
    uv run python scripts/build_embeddings.py --years 2019 2020 --force
"""

import argparse
import logging
import sys
import time
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

_MODEL_NAME = "Snowflake/snowflake-arctic-embed-l-v2.0"
_EMBED_CACHE_DIR = Path(__file__).parent.parent / "docs" / "embeddings"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--years",
        nargs="+",
        type=int,
        default=[2019, 2020],
        help="ACS vintage years to embed (default: 2019 2020)",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Rebuild even if the cache file already exists",
    )
    args = parser.parse_args()

    try:
        import numpy as np
        from sentence_transformers import SentenceTransformer
    except ImportError as exc:
        log.error("Missing dependency: %s — install dev deps with `uv sync --group dev`", exc)
        sys.exit(1)

    from ai_agent.services.column_index import _build_index

    log.info("Loading model %s …", _MODEL_NAME)
    t0 = time.perf_counter()
    model = SentenceTransformer(_MODEL_NAME)
    log.info("Model loaded in %.1fs", time.perf_counter() - t0)

    _EMBED_CACHE_DIR.mkdir(parents=True, exist_ok=True)

    for year in args.years:
        cache_file = _EMBED_CACHE_DIR / f"{year}_embeddings.npy"

        if cache_file.exists() and not args.force:
            log.info("year=%d  cache already exists — skipping (use --force to rebuild)", year)
            continue

        index = _build_index(year)
        if not index:
            log.error("year=%d  no columns found — check docs/descriptions/json/", year)
            sys.exit(1)

        texts = [e["searchable"] for e in index]
        log.info("year=%d  encoding %d passages …", year, len(texts))
        t = time.perf_counter()

        # document prompt for asymmetric retrieval (arctic-embed-l-v2 convention)
        embeddings = model.encode(
            texts,
            prompt_name="document",
            normalize_embeddings=True,
            show_progress_bar=True,
            batch_size=256,
        )
        elapsed = time.perf_counter() - t

        np.save(str(cache_file), embeddings.astype("float32"))
        log.info(
            "year=%d  saved %s  shape=%s  time=%.0fs",
            year, cache_file, embeddings.shape, elapsed,
        )


if __name__ == "__main__":
    main()
