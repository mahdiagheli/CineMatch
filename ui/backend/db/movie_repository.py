import re
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional

from backend.core.config import MOVIES_DAT_PATH
from backend.core.exceptions import DatasetNotReadyError

YEAR_PATTERN = re.compile(r"\((\d{4})\)\s*$")


@dataclass(frozen=True)
class MovieRecord:
    movie_id: int
    title: str
    year: Optional[int]
    genres: List[str]
    title_lower: str
    genres_lower: frozenset[str]


class MovieRepository:
    def __init__(self, dat_path: Path = MOVIES_DAT_PATH):
        self.dat_path = dat_path
        self._movies_by_id: Dict[int, MovieRecord] = {}
        self._movies_list: List[MovieRecord] = []
        self._loaded: bool = False

    @staticmethod
    def _extract_year(title: str) -> Optional[int]:
        match = YEAR_PATTERN.search(title)
        return int(match.group(1)) if match else None

    @staticmethod
    def _read_lines(path: Path) -> List[str]:
        for enc in ("utf-8", "latin-1"):
            try:
                return path.read_text(encoding=enc).splitlines()
            except UnicodeDecodeError:
                continue
        raise DatasetNotReadyError(f"خطا در خواندن encoding فایل {path}")

    def load(self) -> None:
        if not self.dat_path.exists():
            raise DatasetNotReadyError(
                f"فایل دیتاست یافت نشد: {self.dat_path}. لطفاً movies.dat را در data/processed قرار دهید."
            )

        lines = self._read_lines(self.dat_path)
        movies_by_id: Dict[int, MovieRecord] = {}

        for line in lines:
            raw = line.strip()
            if not raw:
                continue
            parts = raw.split("::")
            if len(parts) < 3:
                continue

            try:
                movie_id = int(parts[0].strip())
            except ValueError:
                continue

            title = parts[1].strip()
            genres = [g.strip() for g in parts[2].split("|") if g.strip()]
            year = self._extract_year(title)

            movies_by_id[movie_id] = MovieRecord(
                movie_id=movie_id,
                title=title,
                year=year,
                genres=genres,
                title_lower=title.lower(),
                genres_lower=frozenset(g.lower() for g in genres),
            )

        if not movies_by_id:
            raise DatasetNotReadyError("فایل movies.dat خالی است یا فرمت معتبر ندارد.")

        self._movies_by_id = movies_by_id
        self._movies_list = sorted(movies_by_id.values(), key=lambda m: m.movie_id)
        self._loaded = True

    def ensure_loaded(self) -> None:
        if not self._loaded:
            self.load()

    @property
    def total_count(self) -> int:
        return len(self._movies_list)

    def get_by_id(self, movie_id: int) -> Optional[MovieRecord]:
        self.ensure_loaded()
        return self._movies_by_id.get(movie_id)

    def get_all_ids(self) -> List[int]:
        self.ensure_loaded()
        return [m.movie_id for m in self._movies_list]

    def search(
        self,
        query: str = "",
        limit: int = 30,
        genre: Optional[str] = None,
    ) -> List[MovieRecord]:
        self.ensure_loaded()

        q_norm = query.strip().lower()
        genre_norm = (
            genre.strip().lower()
            if genre and genre.strip() and genre.strip().upper() != "ALL"
            else None
        )

        # فیلتر هم‌زمان روی کل دیتاست MovieLens 1M، و اعمال limit فقط در انتها
        matched: List[MovieRecord] = []
        for movie in self._movies_list:
            if q_norm and q_norm not in movie.title_lower:
                continue
            if genre_norm and genre_norm not in movie.genres_lower:
                continue
            matched.append(movie)

        return matched[:limit]


movie_repository = MovieRepository()