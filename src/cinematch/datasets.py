"""
دیتاست آموزش (بدون وابستگی به torch؛ مستقیم در DataLoader قابل استفاده است).

نمونه = (مشخصات کاربر، favorites، فیلم کاندید، برچسب 0/1). favorites در هر فراخوانی
از «مثبت‌های کاربر منهای خود کاندید» نمونه‌گیری می‌شود، پس کاندید هرگز در favorites نیست و
ترکیب favorites در هر epoch عوض می‌شود (ds.set_epoch(epoch)).
"""
import numpy as np

from .config import K_MAX, TRAIN_KS


class TrainPairDataset:
    def __init__(self, data, ks=TRAIN_KS, k_max=K_MAX, seed=0, random_neg_ratio=0.0):
        self.ks = np.asarray(ks)
        self.k_max, self.seed, self.epoch = k_max, seed, 0
        self.cand_all = np.asarray(data.cand_all, dtype=np.int64)
        feats, self.pos_pool, self.rated, pu, pm, py = [], [], [], [], [], []
        for uid in data.split_ids["train"]:                      # فقط کاربران Train
            movies_u, labels_u = data.user_data[uid]
            pos = movies_u[labels_u == 1].astype(np.int64)
            if len(pos) < 2:                                     # حداقل 1 favorite + 1 کاندید مثبت
                continue
            ui = len(feats)
            feats.append(data.users.loc[uid, ["age_idx", "gender_idx", "occ_idx"]].to_numpy(np.int64))
            self.pos_pool.append(pos)
            self.rated.append(movies_u.astype(np.int64))         # مرتب‌شده
            sel = labels_u != -1                                 # امتیاز 3 حذف
            pu.append(np.full(int(sel.sum()), ui)); pm.append(movies_u[sel].astype(np.int64))
            py.append(labels_u[sel].astype(np.int8))
        self.user_feats = np.stack(feats)
        self.pair_user, self.pair_movie, self.pair_label = map(np.concatenate, (pu, pm, py))
        self.n_pairs = len(self.pair_user)
        self.n_rand = int(round(self.n_pairs * random_neg_ratio))

    def set_epoch(self, epoch):
        self.epoch = int(epoch)

    def __len__(self):
        return self.n_pairs + self.n_rand

    def _random_unrated(self, rng, max_user_tries=50, max_item_tries=30):
        for _ in range(max_user_tries):
            ui = int(self.pair_user[rng.integers(self.n_pairs)])
            rated = self.rated[ui]
            for _ in range(max_item_tries):
                cand = int(self.cand_all[rng.integers(len(self.cand_all))])
                j = np.searchsorted(rated, cand)
                if j >= len(rated) or rated[j] != cand:
                    return ui, cand
            free = np.setdiff1d(self.cand_all, rated)            # کاربر تقریباً همه‌چیز را دیده
            if len(free):
                return ui, int(rng.choice(free))
        raise RuntimeError("فیلم امتیازنداده برای نمونه‌گیری منفی پیدا نشد")

    def __getitem__(self, i):
        if not 0 <= i < len(self):
            raise IndexError(i)
        rng = np.random.Generator(np.random.PCG64([self.seed, self.epoch, int(i)]))
        if i < self.n_pairs:
            ui, cand, label = int(self.pair_user[i]), int(self.pair_movie[i]), int(self.pair_label[i])
        else:
            (ui, cand), label = self._random_unrated(rng), 0
        pool = self.pos_pool[ui]
        k = min(int(rng.choice(self.ks)), len(pool) - 1)
        fav = np.sort(rng.choice(pool[pool != cand], size=k, replace=False))
        fav_idx = np.zeros(self.k_max, dtype=np.int64)
        fav_idx[:k] = fav
        a, g, o = self.user_feats[ui]
        return {"age_idx": np.int64(a), "gender_idx": np.int64(g), "occ_idx": np.int64(o),
                "fav_idx": fav_idx, "fav_len": np.int64(k),
                "candidate_idx": np.int64(cand), "label": np.float32(label)}
