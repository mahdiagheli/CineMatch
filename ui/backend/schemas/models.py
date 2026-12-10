from typing import List, Optional
from pydantic import BaseModel, Field, field_validator
from backend.core.config import K_MAX_FAVORITES, MAX_TOP_K


class MappingItem(BaseModel):
    idx: int
    label: str
    code: Optional[str | int] = None


class MappingsResponse(BaseModel):
    ages: List[MappingItem]
    genders: List[MappingItem]
    occupations: List[MappingItem]


class MovieOut(BaseModel):
    movie_id: int
    title: str
    year: Optional[int] = None
    genres: List[str]


class MovieSearchResponse(BaseModel):
    count: int
    results: List[MovieOut]


class RecommendationRequest(BaseModel):
    age_idx: int = Field(..., ge=0)
    gender_idx: int = Field(..., ge=0)
    occ_idx: int = Field(..., ge=0)
    favorite_movie_ids: List[int] = Field(..., min_length=1, max_length=K_MAX_FAVORITES)
    top_k: int = Field(default=10, ge=1, le=MAX_TOP_K)

    @field_validator("favorite_movie_ids")
    @classmethod
    def validate_unique_positive_ids(cls, v: List[int]) -> List[int]:
        if any(mid <= 0 for mid in v):
            raise ValueError("تمام شناسه‌های movie_id باید عدد صحیح مثبت باشند.")
        if len(set(v)) != len(v):
            raise ValueError("شناسه تکراری در favorite_movie_ids مجاز نیست.")
        return v


class RecommendedMovieOut(BaseModel):
    movie_id: int
    title: str
    year: Optional[int] = None
    genres: List[str]
    score: float


class RecommendationResponse(BaseModel):
    mode: str
    count: int
    recommendations: List[RecommendedMovieOut]