from typing import Optional
from fastapi import APIRouter, Query

from backend.core.config import USE_MOCK_MODEL
from backend.db.movie_repository import movie_repository
from backend.schemas.models import (
    MappingsResponse,
    MovieOut,
    MovieSearchResponse,
    RecommendationRequest,
    RecommendationResponse,
)
from backend.services.mapping_service import mapping_service
from backend.services.recommender_service import recommender_service

router = APIRouter(prefix="/api", tags=["CineMatch API"])


@router.get("/health")
def health_check():
    return {
        "status": "ok",
        "mode": "mock" if USE_MOCK_MODEL else "model",
        "total_movies": movie_repository.total_count,
    }


@router.get("/mappings", response_model=MappingsResponse)
def get_mappings():
    return mapping_service.get_user_mappings()


@router.get("/movies/search", response_model=MovieSearchResponse)
def search_movies(
    q: str = Query(default="", max_length=120),
    limit: int = Query(default=30, ge=1, le=100),
    genre: Optional[str] = Query(default=None),
):
    matched = movie_repository.search(query=q, limit=limit, genre=genre)
    return MovieSearchResponse(
        count=len(matched),
        results=[
            MovieOut(
                movie_id=m.movie_id,
                title=m.title,
                year=m.year,
                genres=m.genres,
            )
            for m in matched
        ],
    )


@router.post("/recommendations", response_model=RecommendationResponse)
def recommend_movies(payload: RecommendationRequest):
    result = recommender_service.get_recommendations(
        age_idx=payload.age_idx,
        gender_idx=payload.gender_idx,
        occ_idx=payload.occ_idx,
        favorite_movie_ids=payload.favorite_movie_ids,
        top_k=payload.top_k,
    )
    return result