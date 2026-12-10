import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from backend.core.config import MAPPINGS_JSON_PATH, PAD_IDX, USE_MOCK_MODEL
from backend.core.exceptions import DatasetNotReadyError, ValidationDomainError
from backend.db.movie_repository import MovieRepository, movie_repository

# برچسب‌های فارسی نمایشی برای کدهای استاندارد MovieLens 1M
AGE_LABELS_FA = {
    1: "زیر ۱۸ سال",
    18: "۱۸ تا ۲۴ سال",
    25: "۲۵ تا ۳۴ سال",
    35: "۳۵ تا ۴۴ سال",
    45: "۴۵ تا ۴۹ سال",
    50: "۵۰ تا ۵۵ سال",
    56: "۵۶ سال به بالا",
}

GENDER_LABELS_FA = {
    "F": "زن",
    "M": "مرد",
}

OCCUPATION_LABELS_FA = {
    0: "سایر / نامشخص",
    1: "دانشگاهی / مدرس",
    2: "هنرمند",
    3: "اداری / دفتری",
    4: "دانشجو",
    5: "خدمات مشتریان",
    6: "پزشک / کادر درمان",
    7: "مدیر اجرایی",
    8: "کشاورز",
    9: "خانه‌دار",
    10: "دانش‌آموز",
    11: "وکیل",
    12: "برنامه‌نویس",
    13: "بازنشسته",
    14: "فروش و بازاریابی",
    15: "دانشمند / پژوهشگر",
    16: "خویش‌فرما / آزاد",
    17: "تکنسین / مهندس",
    18: "پیشه‌ور / فنی",
    19: "بیکار",
    20: "نویسنده",
}


class MappingService:
    def __init__(self, mappings_path: Path = MAPPINGS_JSON_PATH, repo: MovieRepository = movie_repository):
        self.mappings_path = mappings_path
        self.repo = repo
        self._loaded = False

        self.ages: List[Dict[str, Any]] = []
        self.genders: List[Dict[str, Any]] = []
        self.occupations: List[Dict[str, Any]] = []

        self.movie_id_to_idx: Dict[int, int] = {}
        self.movie_idx_to_id: Dict[int, int] = {}

    def load(self) -> None:
        if self.mappings_path.exists():
            try:
                raw = json.loads(self.mappings_path.read_text(encoding="utf-8"))
                self._parse_mappings_json(raw)
                self._loaded = True
                return
            except Exception as exc:
                raise DatasetNotReadyError(f"خطا در بارگذاری mappings.json: {exc}") from exc

        # در حالت اتصال واقعی مدل، نبود mappings.json خطای صریح است
        if not USE_MOCK_MODEL:
            raise DatasetNotReadyError(
                f"فایل Mapping واقعی مدل یافت نشد: {self.mappings_path}"
            )

        # در حالت Mock تا پیش از تحویل mappings.json از ساختار استاندارد استفاده می‌شود
        self._load_mock_defaults()
        self._loaded = True

    
    def _parse_mappings_json(self, raw: Dict[str, Any]) -> None:
        # ساختار واقعی mappings.json تولیدشده توسط Pipeline آموزش
        age_data = raw["age"]
        gender_data = raw["gender"]
        occupation_data = raw["occupation"]

        age_codes = age_data["codes"]
        gender_values = gender_data["values"]
        occupation_count = int(occupation_data["n"])

        # کنترل سازگاری Mapping ویژگی‌های کاربران
        if len(age_codes) != int(age_data["n"]):
            raise ValueError("Age mapping size mismatch.")

        if len(gender_values) != int(gender_data["n"]):
            raise ValueError("Gender mapping size mismatch.")

        if occupation_count != 21:
            raise ValueError("Unexpected occupation mapping size.")

        self.ages = [
            {
                "idx": idx,
                "code": code,
                "label": AGE_LABELS_FA.get(code, str(code)),
            }
            for idx, code in enumerate(age_codes)
        ]

        self.genders = [
            {
                "idx": idx,
                "code": value,
                "label": GENDER_LABELS_FA.get(value, value),
            }
            for idx, value in enumerate(gender_values)
        ]

        self.occupations = [
            {
                "idx": idx,
                "code": idx,
                "label": OCCUPATION_LABELS_FA.get(
                    idx, f"شغل {idx}"
                ),
            }
            for idx in range(occupation_count)
        ]

        # Mapping واقعی فیلم‌ها
        raw_m2i = raw["movie_id_to_idx"]

        self.movie_id_to_idx = {
            int(movie_id): int(movie_idx)
            for movie_id, movie_idx in raw_m2i.items()
        }

        # کنترل صحت اندیس‌های فیلم
        indices = list(self.movie_id_to_idx.values())

        expected_count = int(raw["n_movies"])

        if len(self.movie_id_to_idx) != expected_count:
            raise ValueError("Movie mapping count mismatch.")

        if len(set(indices)) != len(indices):
            raise ValueError("Duplicate movie_idx detected.")

        if set(indices) != set(range(1, expected_count + 1)):
            raise ValueError("Movie indices are not contiguous.")

        if int(raw["pad_idx"]) != PAD_IDX:
            raise ValueError("Unexpected padding index.")

        self.movie_idx_to_id = {
            idx: movie_id
            for movie_id, idx in self.movie_id_to_idx.items()
        }


    def _load_mock_defaults(self) -> None:
        self.ages = [
            {"idx": idx, "code": code, "label": label}
            for idx, (code, label) in enumerate(AGE_LABELS_FA.items())
        ]
        self.genders = [
            {"idx": 0, "code": "F", "label": "زن"},
            {"idx": 1, "code": "M", "label": "مرد"},
        ]
        self.occupations = [
            {"idx": code, "code": code, "label": label}
            for code, label in OCCUPATION_LABELS_FA.items()
        ]

        # ساخت نگاشت موقت Mock از روی دیتاست واقعی (1..N تا pad_idx=0 آزاد بماند)
        self.repo.ensure_loaded()
        all_ids = self.repo.get_all_ids()
        self.movie_id_to_idx = {mid: i + 1 for i, mid in enumerate(all_ids)}
        self.movie_idx_to_id = {i + 1: mid for i, mid in enumerate(all_ids)}

    def ensure_loaded(self) -> None:
        if not self._loaded:
            self.load()

    def get_user_mappings(self) -> Dict[str, List[Dict[str, Any]]]:
        self.ensure_loaded()
        return {
            "ages": self.ages,
            "genders": self.genders,
            "occupations": self.occupations,
        }

    def validate_user_indices(self, age_idx: int, gender_idx: int, occ_idx: int) -> None:
        self.ensure_loaded()
        if age_idx not in {a["idx"] for a in self.ages}:
            raise ValidationDomainError(f"مقدار age_idx نامعتبر است: {age_idx}")
        if gender_idx not in {g["idx"] for g in self.genders}:
            raise ValidationDomainError(f"مقدار gender_idx نامعتبر است: {gender_idx}")
        if occ_idx not in {o["idx"] for o in self.occupations}:
            raise ValidationDomainError(f"مقدار occ_idx نامعتبر است: {occ_idx}")

    def movie_ids_to_indices(self, movie_ids: List[int]) -> List[int]:
        self.ensure_loaded()
        indices: List[int] = []
        for mid in movie_ids:
            idx = self.movie_id_to_idx.get(mid)
            if idx is None or idx == PAD_IDX:
                raise ValidationDomainError(f"شناسه movie_id={mid} در Mapping مدل یافت نشد.")
            indices.append(idx)
        return indices

    def idx_to_movie_id(self, movie_idx: int) -> Optional[int]:
        self.ensure_loaded()
        if movie_idx == PAD_IDX or movie_idx < 0:
            return None
        return self.movie_idx_to_id.get(movie_idx)

    def get_candidate_indices(self) -> List[int]:
        self.ensure_loaded()
        return sorted(self.movie_idx_to_id.keys())


mapping_service = MappingService()