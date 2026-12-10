"""بارگذاری فایل‌های data/processed و ساخت ساختارهای دسترسی سریع."""
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from . import config as C


@dataclass
class Data:
    users: pd.DataFrame      # index = user_id ؛ ستون‌ها: age_idx, gender_idx, occ_idx, split, ...
    movies: pd.DataFrame     # index = movie_idx (1..N)
    G: np.ndarray            # (N+1, 18) ماتریس ژانر؛ ردیف 0 = padding
    genre_names: list
    user_data: dict          # {user_id: (movie_idx[], label[])} ؛ label: 1 مثبت، 0 منفی، -1 خنثی
    split_ids: dict          # {'train'|'val'|'test': آرایه‌ی user_id}
    cand_all: np.ndarray     # movie_idx فیلم‌های کاندید
    pop_arr: np.ndarray      # (N+1,) تعداد امتیاز مثبت در Train


def load_processed(d="data/processed") -> Data:
    d = Path(d)
    users = pd.read_csv(d / "users.csv").set_index("user_id", drop=False)
    movies = pd.read_csv(d / "movies.csv").set_index("movie_idx", drop=False)
    inter = pd.read_csv(d / "interactions.csv.gz").sort_values(["user_id", "movie_idx"])
    G = np.load(d / "movie_genre_matrix.npy")
    genre_names = json.load(open(d / "genres.json", encoding="utf-8"))

    user_data = {uid: (g["movie_idx"].to_numpy(), g["label"].to_numpy())
                 for uid, g in inter.groupby("user_id")}
    split_ids = {s: users.index[users["split"] == s].to_numpy() for s in ("train", "val", "test")}
    cand_all = movies.index[movies["is_candidate"]].to_numpy()
    pop_arr = np.zeros(len(movies) + 1)
    pop_arr[movies.index.to_numpy()] = movies["n_pos_train"].to_numpy()
    return Data(users, movies, G, genre_names, user_data, split_ids, cand_all, pop_arr)


def save_mappings(data: Data, path="data/processed/mappings.json"):
    """فایل قرارداد برای نفر دوم و سوم: اندازه‌ی Embedding ها و نگاشت‌ها."""
    m = data.movies
    mp = {
        "n_movies": int(len(m)),
        "movie_embedding_size": int(len(m)) + 1,     # شامل ردیف 0 = padding
        "pad_idx": 0,
        "k_max": C.K_MAX,
        "age": {"codes": C.AGE_CODES, "n": len(C.AGE_CODES)},
        "gender": {"values": C.GENDERS, "n": len(C.GENDERS)},
        "occupation": {"n": C.N_OCCUPATIONS},
        "genres": data.genre_names,
        "movie_id_to_idx": {str(i): int(x) for i, x in zip(m["movie_id"], m["movie_idx"])},
    }
    json.dump(mp, open(path, "w", encoding="utf-8"), ensure_ascii=False)
    return mp
