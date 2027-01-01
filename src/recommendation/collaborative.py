"""Sparse neighbourhood models and confidence-weighted implicit ALS."""
from dataclasses import dataclass
import joblib
import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix, vstack
from sklearn.preprocessing import normalize
from threadpoolctl import threadpool_limits


@dataclass(frozen=True)
class Weights:
    like: float = 3
    share: float = 4
    completion: float = 3
    skip: float = -2
    dislike: float = -5

    def score(self, e):
        positive = self.like*e.liked + self.share*e.shared + self.completion*e.watch_percentage/100
        return positive.mask(e.skipped.eq(1), self.skip).mask(e.disliked.eq(1), self.dislike)


def count(n):
    if type(n) is not int or n < 1:
        raise ValueError("Expected a positive integer")
    return n


def graph(x, k, minimum, shrink):
    """Blockwise cosine on positive evidence. Retain only directed top-k edges."""
    count(k)
    count(minimum)
    if shrink < 0:
        raise ValueError("Negative shrinkage")
    z = normalize(x.maximum(0).tocsr())
    z.eliminate_zeros()
    mask = z.copy()
    mask.data.fill(1)
    blocks = []
    for start in range(0, z.shape[0], 256):
        sl = slice(start, start+256)
        overlap = (mask[sl] @ mask.T).tocsr()
        n = overlap.data
        overlap.data = (n >= minimum)*n/(n+shrink)
        sim = (z[sl] @ z.T).multiply(overlap).tocsr()
        for i in range(sim.shape[0]):
            a, b = sim.indptr[i:i+2]
            cols, vals = sim.indices[a:b], sim.data[a:b]
            vals[cols == start+i] = 0
            if b-a > k:
                vals[np.lexsort((cols, -vals))[k:]] = 0
        sim.eliminate_zeros()
        blocks.append(sim)
    return vstack(blocks, format="csr")


def solve_rows(x, factors, reg, alpha):
    # Missing pairs have target 0 and confidence 1. Observed terms correct the Gram matrix.
    base = factors.T @ factors + np.eye(factors.shape[1], dtype=np.float32)*reg
    out = np.zeros((x.shape[0], factors.shape[1]), dtype=np.float32)
    for i in range(x.shape[0]):
        a, b = x.indptr[i:i+2]
        if a == b:
            continue
        y, r = factors[x.indices[a:b]], x.data[a:b]
        extra = alpha*np.abs(r)
        out[i] = np.linalg.solve(base + (y.T*extra) @ y, y.T @ ((1+extra)*(r > 0)))
    return out


class Collaborative:
    def __init__(self, videos, events, weights=Weights(), normalization="l2"):
        self.ids = pd.Index(videos.video_id)
        self.users = pd.Index(sorted(events.user_id.unique()), name="user_id")
        self.titles = videos.title.to_numpy()
        r = self.users.get_indexer(events.user_id)
        c = self.ids.get_indexer(events.video_id)
        if (c < 0).any():
            raise ValueError("Event outside catalogue")
        shape = (len(self.users), len(self.ids))
        self.seen = csr_matrix((np.ones(len(r), dtype=np.float32), (r, c)), shape=shape)
        self.raw = csr_matrix((weights.score(events).to_numpy(dtype=np.float32), (r, c)), shape=shape)
        self.raw.data /= self.seen.data
        self.seen.data.fill(1)
        self.x = normalize(self.raw, norm=normalization) if normalization else self.raw
        self.pop = np.asarray(self.raw.maximum(0).sum(axis=0)).ravel()
        self.pop /= max(1, self.pop.max())
        self.graphs = {}
        self.params = {}

    def fit_knn(self, mode, k=20, minimum=1, shrink=5):
        if mode not in ("user", "item"):
            raise ValueError("Choose user or item")
        self.params[mode] = (k, minimum, shrink)
        self.graphs[mode] = graph(self.raw if mode == "user" else self.raw.T, k, minimum, shrink)
        return self

    def fit_als(self, dims=32, reg=.1, alpha=2., iterations=6, seed=7445):
        if reg <= 0 or alpha <= 0:
            raise ValueError("Positive regularization and confidence required")
        items = np.random.default_rng(seed).normal(0, .05, (len(self.ids), count(dims))).astype("f")
        transposed = self.raw.T.tocsr()
        with threadpool_limits(1):
            for _ in range(count(iterations)):
                self.user_factors = solve_rows(self.raw, items, reg, alpha)
                items = solve_rows(transposed, self.user_factors, reg, alpha)
        self.item_factors = items
        return self

    def save(self, path):
        joblib.dump(self, path, compress=3)

    @staticmethod
    def load(path):
        # Load only trusted local artifacts.
        return joblib.load(path)

    def user(self, uid):
        if uid == "NEW":
            return None
        if uid not in self.users:
            raise ValueError("Unknown user. Use U0001 or NEW.")
        return self.users.get_loc(uid)

    def video(self, vid):
        if vid not in self.ids:
            raise ValueError("Unknown video. Use V0001.")
        return self.ids.get_loc(vid)

    def similar(self, mode, i, k):
        count(k)
        ids = self.users if mode == "user" else self.ids
        if i is None:
            return pd.DataFrame(columns=["user_id", "similarity"])
        row = self.graphs[mode][i]
        limit, minimum, shrink = self.params[mode]
        if k > limit:
            x = self.raw if mode == "user" else self.raw.T.tocsr()
            z = normalize(x.maximum(0))
            z.eliminate_zeros()
            mask = z.copy()
            mask.data.fill(1)
            overlap = mask[i] @ mask.T
            n = overlap.data
            overlap.data = (n >= minimum)*n/(n+shrink)
            row = (z[i] @ z.T).multiply(overlap).tocsr()
            row.data[row.indices == i] = 0
            row.eliminate_zeros()
        order = np.lexsort((row.indices, -row.data))[:k]
        return pd.DataFrame({ids.name: ids[row.indices[order]], "similarity": row.data[order]})

    def get_similar_users(self, user_id, k=20):
        return self.similar("user", self.user(user_id), k)

    def get_similar_items(self, video_id, k=20):
        return self.similar("item", self.video(video_id), k)

    def scores(self, mode, i):
        if mode == "user":
            return (self.graphs[mode][i] @ self.x).toarray().ravel()
        if mode == "item":
            return (self.x[i] @ self.graphs[mode]).toarray().ravel()
        if mode == "als":
            return self.item_factors @ self.user_factors[i]
        raise ValueError("Choose user, item or als")

    def rank(self, mode, uid, n=10):
        count(n)
        i = self.user(uid)
        scores = np.zeros(len(self.ids)) if i is None else self.scores(mode, i)
        valid = np.ones(len(scores), bool)
        if i is not None:
            valid[self.seen[i].indices] = False
        pos = np.flatnonzero(valid & (scores > 0))
        top = pos[np.argsort(-scores[pos], kind="stable")[:n]]
        used = len(top)
        if used < n:
            valid[top] = False
            rest = np.flatnonzero(valid)
            rest = rest[np.lexsort((-self.pop[rest], scores[rest] < 0))]
            top = np.r_[top, rest[:n-used]]
            scores[top[used:]] = self.pop[top[used:]]
        return top, scores[top], used

    def recommend(self, mode, uid, n):
        ids, scores, used = self.rank(mode, uid, n)
        return pd.DataFrame({"video_id": self.ids[ids], "title": self.titles[ids],
                             "score": scores, "source": np.where(np.arange(len(ids)) < used,
                                                                 mode, "popularity")})

    def get_user_based_recommendations(self, user_id, top_n=10):
        return self.recommend("user", user_id, top_n)

    def get_item_based_recommendations(self, user_id, top_n=10):
        return self.recommend("item", user_id, top_n)

    def get_als_recommendations(self, user_id, top_n=10):
        return self.recommend("als", user_id, top_n)

    def explain(self, mode, uid, vid):
        i, j = self.user(uid), self.video(vid)
        if i is None:
            return f"Guest popularity: {self.pop[j]:.5f}"
        if self.seen[i, j]:
            return "Excluded: previously interacted with this video."
        score = self.scores(mode, i)[j]
        if score <= 0:
            return f"No positive prediction ({score:.5f}). Fallback popularity: {self.pop[j]:.5f}"
        if mode == "als":
            parts = self.user_factors[i]*self.item_factors[j]
            return f"ALS {score:.5f}. Largest contribution: factor {parts.argmax()+1} (+{parts.max():.5f})"
        if mode == "user":
            parts = self.graphs[mode][i].multiply(self.x[:, j].T)
            ids = self.users
        else:
            parts = self.x[i].multiply(self.graphs[mode][:, j].T)
            ids = self.ids
        parts = parts.tocoo()
        terms = [f"{ids[parts.col[t]]} ({parts.data[t]:+.5f})"
                 for t in np.argsort(-parts.data)[:3] if parts.data[t] > 0]
        return f"{mode} KNN {score:.5f}. Strongest positive contributions: " + ", ".join(terms)

    def explain_user_based_recommendation(self, user_id, video_id):
        return self.explain("user", user_id, video_id)

    def explain_item_based_recommendation(self, user_id, video_id):
        return self.explain("item", user_id, video_id)

