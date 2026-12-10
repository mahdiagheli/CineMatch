import json
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from backend.core.config import K_MAX_FAVORITES
from backend.db.movie_repository import MovieRepository, movie_repository
from backend.main import app
from backend.services.mapping_service import MappingService
from backend.services.recommender_service import RecommenderService

LOCAL_25_MOCK_IDS = {
    1, 2, 260, 318, 356, 364, 480, 527, 589, 593, 608, 858,
    1196, 1197, 1198, 1210, 1270, 1580, 1721, 2028, 2329, 2571, 2762, 2858, 2959,
}


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


# تست ۱: جست‌وجوی واقعی روی دیتاست کامل MovieLens 1M (خارج از ۲۵ فیلم Mock)
def test_1_real_dataset_search_beyond_mock_25(client):
    res = client.get("/api/movies/search", params={"q": "Toy Story 2", "limit": 10})
    assert res.status_code == 200
    data = res.json()
    assert data["count"] >= 1
    found = next((m for m in data["results"] if m["movie_id"] == 3114), None)
    assert found is not None
    assert found["movie_id"] not in LOCAL_25_MOCK_IDS
    assert found["title"] == "Toy Story 2 (1999)"
    assert found["year"] == 1999
    assert "Animation" in found["genres"]


# تست ۲: فیلتر ژانر روی کل دیتاست (نه فقط ۳۰ نتیجه اولیه)
def test_2_genre_filter_across_entire_dataset(client):
    # هیچ‌کدام از ۳۰ فیلم اول movies.dat ژانر Western ندارند
    res = client.get("/api/movies/search", params={"q": "", "genre": "Western", "limit": 30})
    assert res.status_code == 200
    data = res.json()
    assert data["count"] > 0
    for movie in data["results"]:
        assert "Western" in movie["genres"]
        assert movie["movie_id"] > 30


# تست ۳: محدودیت حداکثر ۲۰ Favorite و جلوگیری از لیست خالی یا تکراری
def test_3_favorite_limit_k_max_20(client):
    all_ids = movie_repository.get_all_ids()
    valid_20 = all_ids[:K_MAX_FAVORITES]
    invalid_21 = all_ids[: K_MAX_FAVORITES + 1]

    res_ok = client.post(
        "/api/recommendations",
        json={"age_idx": 0, "gender_idx": 1, "occ_idx": 4, "favorite_movie_ids": valid_20, "top_k": 10},
    )
    assert res_ok.status_code == 200

    res_too_many = client.post(
        "/api/recommendations",
        json={"age_idx": 0, "gender_idx": 1, "occ_idx": 4, "favorite_movie_ids": invalid_21, "top_k": 10},
    )
    assert res_too_many.status_code == 422

    res_empty = client.post(
        "/api/recommendations",
        json={"age_idx": 0, "gender_idx": 1, "occ_idx": 4, "favorite_movie_ids": [], "top_k": 10},
    )
    assert res_empty.status_code == 422

    res_dup = client.post(
        "/api/recommendations",
        json={"age_idx": 0, "gender_idx": 1, "occ_idx": 4, "favorite_movie_ids": [1, 1], "top_k": 10},
    )
    assert res_dup.status_code == 422


# تست ۴: تبدیل شناسه مدل (movie_idx -> movie_id) با Mapping واقعی و رد کردن pad_idx=0

def test_4_model_idx_to_movie_id_mapping_and_pad_exclusion():
    repo = MovieRepository()
    repo.load()

    mapper = MappingService(repo=repo)
    mapper.load()

    service = RecommenderService(repo=repo, mapper=mapper)

    # استفاده از اندیس‌های واقعی Mapping آموزش
    movie_indices = mapper.movie_ids_to_indices([260, 318, 527])
    idx_260, idx_318, idx_527 = movie_indices

    # خروجی ساختگی مدل: شامل padding و اندیس نامعتبر
    fake_scores = [
        (0, 99.9),
        (idx_260, 2.81),
        (idx_318, 2.34),
        (idx_527, 1.92),
        (999999, 50.0),
    ]

    with patch(
        "backend.services.recommender_service.USE_MOCK_MODEL", False
    ), patch(
        "backend.services.recommender_service.model_inference.score_candidates",
        return_value=fake_scores,
    ):
        out = service.get_recommendations(
            age_idx=0,
            gender_idx=1,
            occ_idx=4,
            favorite_movie_ids=[1],
            top_k=10,
        )

    assert out["mode"] == "model"

    ids = [r["movie_id"] for r in out["recommendations"]]

    assert ids == [260, 318, 527]
    assert out["recommendations"][0]["title"] == (
        "Star Wars: Episode IV - A New Hope (1977)"
    )
    assert out["recommendations"][0]["year"] == 1977
    assert "Sci-Fi" in out["recommendations"][0]["genres"]


# تست ۵: تغییر ورودی (Favorite یا پروفایل) نباید نتیجه قبلی ثابت بماند
def test_5_changed_favorites_produce_different_recommendations(client):
    res_a = client.post(
        "/api/recommendations",
        json={"age_idx": 0, "gender_idx": 1, "occ_idx": 4, "favorite_movie_ids": [1], "top_k": 10},
    ).json()
    res_b = client.post(
        "/api/recommendations",
        json={"age_idx": 0, "gender_idx": 1, "occ_idx": 4, "favorite_movie_ids": [260, 2571], "top_k": 10},
    ).json()

    ids_a = [m["movie_id"] for m in res_a["recommendations"]]
    ids_b = [m["movie_id"] for m in res_b["recommendations"]]
    assert ids_a != ids_b


# تست ۶: حفظ Score خام (منفی، مثبت، بزرگ‌تر از ۱) و مرتب‌سازی نزولی

def test_6_raw_logit_scores_sorting_and_preservation():
    repo = MovieRepository()
    repo.load()

    mapper = MappingService(repo=repo)
    mapper.load()

    service = RecommenderService(repo=repo, mapper=mapper)

    idx_260, idx_318, idx_527 = mapper.movie_ids_to_indices(
        [260, 318, 527]
    )

    # امتیازهای نامرتب شامل عدد منفی و بزرگ‌تر از ۱
    fake_scores = [
        (idx_318, -1.25),
        (idx_527, 3.45),
        (idx_260, 0.55),
    ]

    with patch(
        "backend.services.recommender_service.USE_MOCK_MODEL", False
    ), patch(
        "backend.services.recommender_service.model_inference.score_candidates",
        return_value=fake_scores,
    ):
        out = service.get_recommendations(
            age_idx=0,
            gender_idx=1,
            occ_idx=4,
            favorite_movie_ids=[1],
            top_k=10,
        )

    scores = [r["score"] for r in out["recommendations"]]

    assert scores == [3.45, 0.55, -1.25]
    assert [r["movie_id"] for r in out["recommendations"]] == [
        527, 260, 318
    ]

# تست ۷: در حالت Model نبود یا خطای مدل باید خطای 503 برگردد (نه Fallback به Mock)
def test_7_model_unavailable_returns_503_without_mock_fallback(client):
    with patch("backend.services.recommender_service.USE_MOCK_MODEL", False), \
         patch("backend.services.recommender_service.model_inference.score_candidates", side_effect=RuntimeError("Model not loaded")):
        res = client.post(
            "/api/recommendations",
            json={"age_idx": 0, "gender_idx": 1, "occ_idx": 4, "favorite_movie_ids": [1], "top_k": 10},
        )
    assert res.status_code == 503
    assert "detail" in res.json()


# تست ۸: تطابق ترتیب و مقادیر Mappingهای API با فایل mappings.json

def test_8_mappings_match_training_mapping_order():
    repo = MovieRepository()
    repo.load()

    mapper = MappingService(repo=repo)
    mapper.load()

    user_maps = mapper.get_user_mappings()

    assert [(a["code"], a["idx"]) for a in user_maps["ages"]] == [
        (1, 0),
        (18, 1),
        (25, 2),
        (35, 3),
        (45, 4),
        (50, 5),
        (56, 6),
    ]

    assert [(g["code"], g["idx"]) for g in user_maps["genders"]] == [
        ("F", 0),
        ("M", 1),
    ]

    assert [(o["code"], o["idx"]) for o in user_maps["occupations"]] == [
        (i, i) for i in range(21)
    ]

    assert len(mapper.movie_id_to_idx) == 3883
    assert mapper.movie_id_to_idx[260] == 258

# تست ۹: بررسی نهایی خروجی Recommendation (حذف Favoriteها + بازیابی متادیتا از MovieLens)
def test_9_end_to_end_recommendations_exclude_favorites_and_match_dataset(client):
    favorites = [1, 260, 318]
    res = client.post(
        "/api/recommendations",
        json={"age_idx": 2, "gender_idx": 1, "occ_idx": 4, "favorite_movie_ids": favorites, "top_k": 10},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["count"] == 10
    assert len(data["recommendations"]) == 10

    prev_score = float("inf")
    for item in data["recommendations"]:
        assert item["movie_id"] not in favorites
        repo_movie = movie_repository.get_by_id(item["movie_id"])
        assert repo_movie is not None
        assert item["title"] == repo_movie.title
        assert item["year"] == repo_movie.year
        assert item["genres"] == repo_movie.genres
        assert item["score"] <= prev_score
        prev_score = item["score"]