"""الگوریتم‌های پایه به‌شکل توابع امتیازدهی."""
import numpy as np


def make_baselines(data, seed=1):
    rng = np.random.default_rng(seed)
    Gf = data.G.astype(float)
    gnorm = np.maximum(np.linalg.norm(Gf, axis=1), 1e-12)
    pop = data.pop_arr
    pop_norm = pop / pop.max()

    def random_fn(user, fav, cands):
        return rng.random(len(cands))

    def popularity_fn(user, fav, cands):
        return pop[cands]

    def content_pure_fn(user, fav, cands):
        prof = Gf[fav].mean(axis=0)                        # پروفایل ژانری از favorites
        cos = (Gf[cands] @ prof) / (gnorm[cands] * max(np.linalg.norm(prof), 1e-12))
        return np.round(cos, 6)

    def content_pop_fn(user, fav, cands):                   # تساوی‌ها با محبوبیت شکسته می‌شوند
        return content_pure_fn(user, fav, cands) + 1e-7 * pop_norm[cands]

    return {"Random": random_fn, "Popularity": popularity_fn,
            "Content-Based (pure)": content_pure_fn, "Content-Based + pop": content_pop_fn}
