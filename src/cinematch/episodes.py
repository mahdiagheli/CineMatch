"""ساخت Episode: شبیه‌سازی کاربر جدید (k favorite ورودی + بقیه‌ی تعاملات به‌عنوان هدف)."""
import numpy as np

from .config import MIN_HOLDOUT


def build_episodes(data, user_ids, k, seed=0):
    eps = []
    for uid in user_ids:
        movies_u, labels_u = data.user_data[uid]
        pos = movies_u[labels_u == 1]
        if len(pos) < k + MIN_HOLDOUT:
            continue                                   # مثبت کافی ندارد
        rng = np.random.default_rng([seed, k, int(uid)])
        fav = np.sort(rng.choice(pos, size=k, replace=False))
        keep = ~np.isin(movies_u, fav)
        eps.append({
            "user_id": int(uid), "k": k,
            "age_idx": int(data.users.at[uid, "age_idx"]),
            "gender_idx": int(data.users.at[uid, "gender_idx"]),
            "occ_idx": int(data.users.at[uid, "occ_idx"]),
            "fav": fav,
            "tgt_movie": movies_u[keep],
            "tgt_label": labels_u[keep],
        })
    return eps
