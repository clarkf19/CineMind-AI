from typing import List, Optional

import logging
import traceback

import pandas as pd
from fastapi import APIRouter, Request, HTTPException
from pydantic import BaseModel

logger = logging.getLogger("backend.api.routes")

router = APIRouter()


class SearchItem(BaseModel):
    title: str
    similarity_score: Optional[float] = None
    genres: List[str]
    vote_average: Optional[float]
    popularity: Optional[float]
    overview: Optional[str]
    # optional fields that may help the frontend map UI
    id: Optional[int] = None
    poster_path: Optional[str] = None
    release_date: Optional[str] = None
    # new fields
    reasons: Optional[List[str]] = None
    semantic_score: Optional[float] = None
    genre_score: Optional[float] = None
    keyword_score: Optional[float] = None
    content_score: Optional[float] = None
    rating_score: Optional[float] = None
    popularity_score: Optional[float] = None
    final_score: Optional[float] = None


class SearchResponse(BaseModel):
    results: List[SearchItem]


def _get_engine(request: Request):
    """Return the shared search engine, creating it if startup could not."""
    engine = getattr(request.app.state, "search_engine", None)
    if engine is None:
        try:
            from backend.embeddings.semantic_search import SemanticMovieSearch

            logger.info("Lazily initializing SemanticMovieSearch for request")
            engine = SemanticMovieSearch()
            request.app.state.search_engine = engine
            logger.info("Lazy initialization complete")
        except Exception as exc:
            logger.error("Failed to initialize search engine on demand: %s", exc)
            logger.debug(traceback.format_exc())
            raise HTTPException(status_code=500, detail=f"Search engine unavailable: {exc}")
    return engine


def _search(engine, query: str) -> List[dict]:
    try:
        return engine.search(query, top_n=40)
    except Exception as exc:
        logger.error("Search execution failed for query=%s: %s", query, exc)
        logger.debug(traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"Search failed: {exc}")


def _build_item(engine, movie_id: int, match: Optional[dict] = None) -> Optional[SearchItem]:
    """Describe one movie, with its scores when it came from a search."""
    metadata = engine.store.metadata
    rows = metadata[metadata["movieId"] == movie_id]
    if rows.empty:
        return None

    # Missing CSV cells are read as NaN, which is not valid JSON
    row = {key: None if pd.isna(value) else value for key, value in rows.iloc[0].items()}
    match = match or {}

    return SearchItem(
        id=movie_id,
        title=row["title"],
        genres=[g.strip() for g in (row["genres"] or "").split("|") if g.strip()],
        vote_average=row["vote_average"],
        popularity=row["popularity"],
        overview=row["overview"],
        release_date=engine.release_dates.get(movie_id),
        similarity_score=match.get("semantic_score"),
        reasons=match.get("reasons"),
        semantic_score=match.get("semantic_score"),
        genre_score=match.get("genre_score"),
        keyword_score=match.get("keyword_score"),
        content_score=match.get("content_score"),
        rating_score=match.get("rating_score"),
        popularity_score=match.get("popularity_score"),
        final_score=match.get("final_score"),
    )


@router.get("/health")
async def health(request: Request):
    """Report whether search is ready, for the hosting platform's checks."""
    if getattr(request.app.state, "search_engine", None) is None:
        raise HTTPException(status_code=503, detail="Search engine is not loaded")
    return {"status": "ok"}


@router.get("/search", response_model=SearchResponse)
async def search_movies(request: Request, q: str):
    """Return up to 40 movies matching a natural-language query."""
    logger.info("Received search request: q=%s", q)

    if not q.strip():
        logger.warning("Bad request: empty query")
        raise HTTPException(status_code=400, detail="query parameter 'q' is required")

    engine = _get_engine(request)
    results = [_build_item(engine, match["id"], match) for match in _search(engine, q)]

    logger.info("Returning %d results for query=%s", len(results), q)
    return {"results": results}


@router.get("/movie/{movie_id}", response_model=SearchItem)
async def get_movie(request: Request, movie_id: int, q: Optional[str] = None):
    """Return one movie by its TMDB id.

    Pass the search query that led here as ``q`` to include the match scores.
    """
    engine = _get_engine(request)

    match = None
    if q and q.strip():
        match = next((m for m in _search(engine, q) if m["id"] == movie_id), None)

    movie = _build_item(engine, movie_id, match)
    if movie is None:
        raise HTTPException(status_code=404, detail="Movie not found")
    return movie
