
from pathlib import Path
import sys
from typing import List, Tuple

import numpy as np
import torch

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = PROJECT_ROOT / "src"
DATA_DIR = PROJECT_ROOT / "data" / "processed"
CHECKPOINT_PATH = PROJECT_ROOT / "artifacts" / "best_model.pt"
GENRE_MATRIX_PATH = DATA_DIR / "movie_genre_matrix.npy"

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from cinematch.models.wide_deep import WideDeepModel
from cinematch.models.scoring import make_score_fn


class WideAndDeepInference:

    def __init__(self) -> None:
        self.device = torch.device("cpu")
        self.model = None
        self.score_fn = None
        self._is_loaded = False

    def load_model(self) -> None:
        if self._is_loaded:
            return

        if not CHECKPOINT_PATH.exists():
            raise FileNotFoundError(
                f"Model checkpoint not found: {CHECKPOINT_PATH}"
            )

        if not GENRE_MATRIX_PATH.exists():
            raise FileNotFoundError(
                f"Genre matrix not found: {GENRE_MATRIX_PATH}"
            )

        checkpoint = torch.load(
            CHECKPOINT_PATH,
            map_location=self.device,
            weights_only=True,
        )

        required_keys = {
            "model_state_dict",
            "model_config",
        }

        if not required_keys.issubset(checkpoint.keys()):
            raise ValueError(
                "Checkpoint does not contain the required model information."
            )

        genre_matrix = np.load(GENRE_MATRIX_PATH)

        if genre_matrix.shape != (3884, 18):
            raise ValueError(
                f"Unexpected genre matrix shape: {genre_matrix.shape}"
            )

        if not np.all(genre_matrix[0] == 0):
            raise ValueError("Genre matrix padding row must be zero.")

        model_config = checkpoint["model_config"]

        self.model = WideDeepModel(
            genre_matrix=torch.from_numpy(
                genre_matrix.astype(np.float32)
            ),
            n_age=7,
            n_gender=2,
            n_occupations=21,
            **model_config,
        )

        self.model.load_state_dict(
            checkpoint["model_state_dict"],
            strict=True,
        )

        self.model.to(self.device)
        self.model.eval()

        self.score_fn = make_score_fn(
            self.model,
            device=self.device,
            batch_size=512,
        )

        self._is_loaded = True

    def score_candidates(
        self,
        age_idx: int,
        gender_idx: int,
        occ_idx: int,
        favorite_movie_idxs: List[int],
        candidate_movie_idxs: List[int],
    ) -> List[Tuple[int, float]]:

        if not self._is_loaded:
            self.load_model()

        if not 0 <= age_idx < 7:
            raise ValueError("Invalid age_idx.")

        if not 0 <= gender_idx < 2:
            raise ValueError("Invalid gender_idx.")

        if not 0 <= occ_idx < 21:
            raise ValueError("Invalid occ_idx.")

        if len(favorite_movie_idxs) > 20:
            raise ValueError("Maximum number of favorites is 20.")

        if any(idx <= 0 or idx > 3883 for idx in favorite_movie_idxs):
            raise ValueError("Invalid favorite movie index.")

        if any(idx <= 0 or idx > 3883 for idx in candidate_movie_idxs):
            raise ValueError("Invalid candidate movie index.")

        if len(candidate_movie_idxs)==0 :
            return []

        user = {
            "age_idx": age_idx,
            "gender_idx": gender_idx,
            "occ_idx": occ_idx,
        }

        scores = self.score_fn(
            user,
            favorite_movie_idxs,
            candidate_movie_idxs,
        )

        ranked = [
            (int(movie_idx), float(score))
            for movie_idx, score in zip(candidate_movie_idxs, scores)
        ]

        ranked.sort(key=lambda item: item[1], reverse=True)

        return ranked


model_inference = WideAndDeepInference()
