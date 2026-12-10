import math
from typing import Any, Dict, List, Tuple

from backend.core.config import PAD_IDX, USE_MOCK_MODEL
from backend.core.exceptions import ModelUnavailableError, ValidationDomainError
from backend.db.movie_repository import MovieRepository, movie_repository
from backend.services.mapping_service import MappingService, mapping_service
from ml.inference import model_inference


class RecommenderService:
    def __init__(
        self,
        repo: MovieRepository = movie_repository,
        mapper: MappingService = mapping_service,
    ):
        self.repo = repo
        self.mapper = mapper

    def _mock_score_candidates(
        self,
        age_idx: int,
        gender_idx: int,
        occ_idx: int,
        favorite_movie_ids: List[int],
        candidate_movie_idxs: List[int],
    ) -> List[Tuple[int, float]]:
        # محاسبه ژانر فیلم‌های محبوب کاربر برای شبیه‌سازی منطقی در حالت Mock
        fav_genres = set()
        for mid in favorite_movie_ids:
            movie = self.repo.get_by_id(mid)
            if movie:
                fav_genres.update(movie.genres)

        scored: List[Tuple[int, float]] = []
        for idx in candidate_movie_idxs:
            if idx == PAD_IDX:
                continue
            mid = self.mapper.idx_to_movie_id(idx)
            if mid is None:
                continue
            movie = self.repo.get_by_id(mid)
            if not movie:
                continue

            overlap = sum(1 for g in movie.genres if g in fav_genres)
            bias = ((age_idx + 1) * 3 + (gender_idx + 1) * 5 + (occ_idx + 1) * 7 + (mid % 17)) % 11
            # Logit خام شبیه‌سازی‌شده (می‌تواند منفی یا بزرگ‌تر از ۱ باشد)
            raw_logit = -0.45 + (overlap * 0.92) + (bias * 0.08)
            scored.append((idx, round(raw_logit, 4)))

        scored.sort(key=lambda pair: pair[1], reverse=True)
        return scored

    @staticmethod
    def _sanitize_and_sort_scores(raw_ranked: List[Tuple[Any, Any]]) -> List[Tuple[int, float]]:
        valid_ranked: List[Tuple[int, float]] = []
        for item in raw_ranked:
            try:
                raw_idx, raw_score = item
                idx_val = int(raw_idx)
                score_val = float(raw_score)
            except (TypeError, ValueError):
                continue

            if not math.isfinite(score_val):
                continue

            valid_ranked.append((idx_val, score_val))

        valid_ranked.sort(key=lambda pair: pair[1], reverse=True)
        return valid_ranked

    def get_recommendations(
        self,
        age_idx: int,
        gender_idx: int,
        occ_idx: int,
        favorite_movie_ids: List[int],
        top_k: int = 10,
    ) -> Dict[str, Any]:
        # ۱. اعتبارسنجی ویژگی‌های کاربر و وجود تمام فیلم‌های انتخابی در دیتاست MovieLens 1M
        self.mapper.validate_user_indices(age_idx, gender_idx, occ_idx)
        for mid in favorite_movie_ids:
            if self.repo.get_by_id(mid) is None:
                raise ValidationDomainError(
                    f"فیلم با شناسه movie_id={mid} در دیتاست MovieLens 1M وجود ندارد."
                )

        favorite_movie_idxs = self.mapper.movie_ids_to_indices(favorite_movie_ids)
        candidate_movie_idxs = self.mapper.get_candidate_indices()

        # ۲. مرحله اول: امتیازدهی توسط مدل (یا Mock در حالت آزمایشی)
        if USE_MOCK_MODEL:
            mode = "mock"
            raw_ranked = self._mock_score_candidates(
                age_idx, gender_idx, occ_idx, favorite_movie_ids, candidate_movie_idxs
            )
        else:
            mode = "model"
            try:
                raw_ranked = model_inference.score_candidates(
                    age_idx=age_idx,
                    gender_idx=gender_idx,
                    occ_idx=occ_idx,
                    favorite_movie_idxs=favorite_movie_idxs,
                    candidate_movie_idxs=candidate_movie_idxs,
                )
            except Exception as exc:
                raise ModelUnavailableError(f"خطا در اجرای مدل Wide & Deep: {exc}") from exc

            if not raw_ranked:
                raise ModelUnavailableError("مدل هیچ امتیاز کاندیدی برنگرداند.")

        # ۳. فیلتر Logitهای نامعتبر و مرتب‌سازی قطعی نزولی بر اساس Score خام مدل
        sorted_ranked = self._sanitize_and_sort_scores(raw_ranked)

        # ۴. تبدیل movie_idx -> movie_id، فیلتر pad_idx=0 و Favoriteها، و بازیابی از Repository
        favorite_set = set(favorite_movie_ids)
        seen_movie_ids = set()
        recommendations: List[Dict[str, Any]] = []

        for movie_idx, score in sorted_ranked:
            if movie_idx == PAD_IDX:
                continue

            movie_id = self.mapper.idx_to_movie_id(movie_idx)
            if movie_id is None or movie_id in favorite_set or movie_id in seen_movie_ids:
                continue

            movie = self.repo.get_by_id(movie_id)
            if movie is None:
                continue

            seen_movie_ids.add(movie_id)
            recommendations.append(
                {
                    "movie_id": movie.movie_id,
                    "title": movie.title,
                    "year": movie.year,
                    "genres": movie.genres,
                    "score": score,
                }
            )
            if len(recommendations) >= top_k:
                break

        if not recommendations:
            raise ModelUnavailableError("هیچ فیلم معتبری پس از تبدیل شناسه‌ها برای نمایش باقی نماند.")

        return {
            "mode": mode,
            "count": len(recommendations),
            "recommendations": recommendations,
        }


recommender_service = RecommenderService()