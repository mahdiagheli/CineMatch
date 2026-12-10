import numpy as np


def episode_metrics(ranked, relevant, k=10):
    """Precision / Recall / Recall-capped / NDCG / HitRate برای یک Episode."""
    ranked = np.asarray(ranked)[:k]
    n_rel = len(relevant)
    hit = np.isin(ranked, relevant)
    hits = int(hit.sum())
    disc = 1 / np.log2(np.arange(2, k + 2))
    dcg = (hit * disc[:len(hit)]).sum()
    idcg = disc[:min(n_rel, k)].sum()
    return {"precision": hits / k,
            "recall": hits / n_rel,
            "recall_capped": hits / min(n_rel, k),
            "ndcg": dcg / idcg,
            "hit_rate": float(hits > 0)}
