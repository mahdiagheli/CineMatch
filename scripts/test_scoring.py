
import numpy as np

from cinematch.data import load_processed
from cinematch.models.wide_deep import WideDeepModel
from cinematch.models.scoring import make_score_fn


def main():
    data = load_processed()

    model = WideDeepModel(
        genre_matrix=data.G,
        embedding_dim=32,
        demographic_embedding_dim=8,
        hidden_dims=(256, 128),
        dropout=0.2,
    )

    score_fn = make_score_fn(model)

    user = {
        "age_idx": 2,
        "gender_idx": 1,
        "occ_idx": 4,
    }

    fav = np.array([1, 10, 25], dtype=np.int64)
    cands = data.cand_all[:100]

    scores = score_fn(user, fav, cands)

    print("Candidate count:", len(cands))
    print("Score shape:", scores.shape)
    print("Score dtype:", scores.dtype)
    print("Finite scores:", np.isfinite(scores).all())
    print("Top 10 movie_idx:", cands[np.argsort(-scores)[:10]])


if __name__ == "__main__":
    main()
