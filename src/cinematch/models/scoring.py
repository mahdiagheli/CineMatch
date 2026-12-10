
import numpy as np
import torch

from cinematch.config import K_MAX


def make_score_fn(model, device="cpu", batch_size=512):
    device = torch.device(device)
    model = model.to(device)
    model.eval()

    @torch.inference_mode()
    def score_fn(user, fav, cands):
        fav = np.asarray(fav, dtype=np.int64)
        cands = np.asarray(cands, dtype=np.int64)

        if fav.ndim != 1 or cands.ndim != 1:
            raise ValueError("fav و cands باید آرایه یک‌بعدی باشند.")

        if len(fav) > K_MAX:
            raise ValueError(f"تعداد Favoriteها نباید بیشتر از {K_MAX} باشد.")

        if len(cands) == 0:
            return np.empty(0, dtype=np.float32)

        fav_padded = np.zeros(K_MAX, dtype=np.int64)
        fav_padded[:len(fav)] = fav

        all_scores = []

        for start in range(0, len(cands), batch_size):
            candidate_batch = cands[start:start + batch_size]
            current_size = len(candidate_batch)

            batch = {
                "age_idx": torch.full(
                    (current_size,), int(user["age_idx"]),
                    dtype=torch.long, device=device
                ),
                "gender_idx": torch.full(
                    (current_size,), int(user["gender_idx"]),
                    dtype=torch.long, device=device
                ),
                "occ_idx": torch.full(
                    (current_size,), int(user["occ_idx"]),
                    dtype=torch.long, device=device
                ),
                "fav_idx": torch.as_tensor(
                    np.repeat(fav_padded[None, :], current_size, axis=0),
                    dtype=torch.long, device=device
                ),
                "candidate_idx": torch.tensor(
                    candidate_batch.copy(),
                    dtype=torch.long,
                    device=device,
                ),
            }

            logits = model(batch)
            all_scores.append(logits.cpu().numpy())

        return np.concatenate(all_scores).astype(np.float32)

    return score_fn
