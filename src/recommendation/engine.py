import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize


class Engine:
    """Rank one sparse query at a time. NEW is a guest without history."""
    def __init__(self, videos, events):
        self.v = videos.reset_index(drop=True)
        self.categories = self.v.category.tolist()
        self.topics = self.v.tags.str.split(",").str[1].fillna("").tolist()
        self.ids = pd.Index(self.v.video_id)
        self.users = pd.Index(sorted(events.user_id.unique()))
        vec = TfidfVectorizer(stop_words="english", dtype=np.float32, sublinear_tf=True)
        self.x = vec.fit_transform(self.v.text).tocsr()
        self.words = vec.get_feature_names_out()
        rows = self.users.get_indexer(events.user_id)
        cols = self.ids.get_indexer(events.video_id)
        weights = csr_matrix((events.weight.to_numpy(dtype="float32"), (rows, cols)),
                             shape=(len(self.users), len(self.ids)))
        self.seen = weights.copy()
        self.seen.data[:] = 1
        self.profile = normalize(weights @ self.x).tocsr()
        pop = np.asarray(weights.maximum(0).sum(axis=0)).ravel()
        self.pop = pop / max(1, pop.max())
        self.preferences = events.groupby(["user_id", "category"]).weight.sum().clip(lower=0)

    def user(self, uid):
        if uid == "NEW":
            return None
        if uid not in self.users:
            raise ValueError("Unknown user. Try U0001 or NEW.")
        return self.users.get_loc(uid)

    def video(self, vid):
        if vid not in self.ids:
            raise ValueError("Unknown video. Try V0001.")
        return self.ids.get_loc(vid)

    def rank(self, scores, excluded, n, method, diversify=False):
        if not isinstance(n, int) or n < 1:
            raise ValueError("top_n must be a positive integer")
        scores = scores.copy()
        scores[excluded] = -np.inf
        order = np.argsort(-scores, kind="stable")
        if diversify:
            # Limit repetition in the first ten slots, then backfill if needed.
            chosen, counts = [], {}
            for j in order:
                if len(chosen) == min(n, 10) or not np.isfinite(scores[j]):
                    break
                cat, topic = self.categories[j], self.topics[j]
                if counts.get(cat, 0) >= 7 or counts.get(topic, 0) >= 4:
                    continue
                chosen.append(j)
                for key in (cat, topic):
                    counts[key] = counts.get(key, 0) + 1
            order = np.r_[np.asarray(chosen, dtype=int), order[~np.isin(order, chosen)]]
        order = order[:n]
        order = order[np.isfinite(scores[order])]
        out = self.v.iloc[order][["video_id", "title", "category"]].copy()
        out["score"] = scores[order]
        out["method"] = method
        return out.reset_index(drop=True)

    def get_similar_videos(self, video_id, top_n=10):
        j = self.video(video_id)
        return self.rank((self.x @ self.x[j].T).toarray().ravel(), [j], top_n, "cosine")

    def get_user_recommendations(self, user_id, top_n=10, *, baseline=False):
        i = self.user(user_id)
        excluded = [] if i is None else self.seen[i].indices
        if baseline or i is None or not self.profile[i].nnz or self.profile[i].data.max() <= 0:
            return self.rank(self.pop, excluded, top_n, "popularity")
        scores = (self.x @ self.profile[i].T).toarray().ravel()
        return self.rank(scores, excluded, top_n, "cosine", diversify=True)

    def get_user_interests(self, user_id):
        if self.user(user_id) is None:
            return pd.DataFrame(columns=["category", "interest_pct"])
        s = self.preferences.loc[user_id].sort_values(ascending=False)
        return (100*s/(s.sum() or 1)).round(2).rename("interest_pct").reset_index()

    def explain_recommendation(self, user_id, video_id):
        i, j = self.user(user_id), self.video(video_id)
        if i is not None and j in self.seen[i].indices:
            return "Excluded: already watched, skipped or disliked."
        if i is None or not self.profile[i].nnz or self.profile[i].data.max() <= 0:
            return f"Popularity fallback: normalized positive engagement {self.pop[j]:.4f}"
        parts = self.profile[i].multiply(self.x[j]).tocoo()
        terms = [self.words[parts.col[k]] for k in np.argsort(-parts.data)[:5] if parts.data[k] > 0]
        return (f"{self.v.category.iloc[j]} | cosine {parts.sum():.4f} | "
                f"strongest matching terms: {', '.join(terms) or 'none'}")
