"""TF-IDF index used by search, optionally saved ahead of time.

Building the index parses 45 MB of CSV, which is too slow and too heavy for a
small server. ``python -m backend.prepare`` saves it so the server can load it.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import joblib

CONTENT_INDEX_PATH = (
    Path(__file__).resolve().parents[2] / "data" / "cache" / "content_index.joblib"
)


def build_content_index() -> tuple[Any, Any]:
    """Return the fitted vectorizer and the movie matrix, in dataset order."""
    from backend.recommenders.content_based import ContentBasedRecommender

    recommender = ContentBasedRecommender()
    return recommender.vectorizer, recommender.tfidf_matrix


def save_content_index() -> None:
    CONTENT_INDEX_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(build_content_index(), CONTENT_INDEX_PATH)


def load_content_index() -> tuple[Any, Any]:
    if CONTENT_INDEX_PATH.exists():
        return joblib.load(CONTENT_INDEX_PATH)
    return build_content_index()
