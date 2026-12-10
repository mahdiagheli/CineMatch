"""
پروتکل ارزیابی یکسان برای همه‌ی مدل‌ها.

هر مدل یک تابع امتیازدهی است:  score_fn(user, fav, cands) -> آرایه‌ی امتیاز به طول len(cands)
  user  = {"age_idx": int, "gender_idx": int, "occ_idx": int}
  fav   = آرایه‌ی movie_idx فیلم‌های مورد علاقه (بدون padding)
  cands = آرایه‌ی movie_idx کاندیدها (همه‌ی فیلم‌های کاندید منهای fav)
"""
import numpy as np
import pandas as pd

from .config import EVAL_KS, TOPK
from .episodes import build_episodes
from .metrics import episode_metrics

METRICS = ["precision", "recall", "recall_capped", "ndcg", "hit_rate"]


def evaluate(data, eps, score_fn, topk=TOPK, seed=0):
    tie_rng = np.random.default_rng(seed)
    rows = []
    for e in eps:
        cands = data.cand_all[~np.isin(data.cand_all, e["fav"])]
        relevant = e["tgt_movie"][e["tgt_label"] == 1]
        user = {"age_idx": e["age_idx"], "gender_idx": e["gender_idx"], "occ_idx": e["occ_idx"]}
        s = np.asarray(score_fn(user, e["fav"], cands), dtype=float)
        if s.shape != (len(cands),):
            raise ValueError(f"score_fn باید {len(cands)} امتیاز بدهد، نه شکل {s.shape}")
        if np.isnan(s).any():
            raise ValueError("score_fn مقدار NaN داده است")
        perm = tie_rng.permutation(len(cands))               # شکستن تساوی بدون سوگیری
        order = np.argsort(-s[perm], kind="stable")[:topk]
        rows.append(episode_metrics(cands[perm[order]], relevant, topk))
    return pd.DataFrame(rows).mean()


def run_all(data, models, split, ks=EVAL_KS, seeds=range(5)):
    """models = {نام: score_fn}. split فقط 'val' یا 'test' (هرگز 'train')."""
    if split not in ("val", "test"):
        raise ValueError("ارزیابی فقط روی val یا test")
    ids = data.split_ids[split]
    rows = []
    for k in ks:
        for seed in seeds:
            eps = build_episodes(data, ids, k, seed)
            for name, fn in models.items():
                m = evaluate(data, eps, fn, seed=seed)
                rows.append({"model": name, "split": split, "k": k, "seed": seed,
                             "n_episodes": len(eps), **m.to_dict()})
    return pd.DataFrame(rows)


def summarize(res):
    """جدول mean ± std روی seed ها (ابتدا میانگین روی k ها)."""
    order = list(dict.fromkeys(res["model"]))
    per_seed = res.groupby(["model", "seed"])[METRICS].mean()
    s = per_seed.groupby("model").agg(["mean", "std"]).reindex(order)
    return pd.DataFrame({m: s[m]["mean"].map("{:.4f}".format) + " ± " + s[m]["std"].map("{:.4f}".format)
                         for m in METRICS})
