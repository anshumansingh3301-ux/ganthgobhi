import numpy as np
import pandas as pd
from src.preprocessing.data import ROOT
from src.recommendation.engine import Engine

CUTOFF = pd.Timestamp("2025-10-01")


def split(v, e):
    catalog = v[v.upload_date < CUTOFF]
    train = e[e.timestamp < CUTOFF]
    test = e[(e.timestamp >= CUTOFF) & e.video_id.isin(catalog.video_id)]
    return catalog, train, test


def evaluate(v, e):
    catalog, train, test = split(v, e)
    model = Engine(catalog, train)
    relevant = test[(test.disliked == 0) & (test.skipped == 0) &
                    ((test.watch_percentage >= 75) | (test.liked == 1) | (test.shared == 1))]
    truth = relevant.groupby("user_id").video_id.agg(set)
    discounts = 1 / np.log2(np.arange(2, 12))
    rows = []
    for baseline in [False, True]:
        metrics, recommended = [], set()
        for uid, positives in truth.items():
            key = uid if uid in model.users else "NEW"
            if key != "NEW":
                positives = positives.difference(model.ids[model.seen[model.user(key)].indices])
            if not positives:
                continue
            ids = model.get_user_recommendations(key, baseline=baseline).video_id
            recommended.update(ids)
            hits = ids.isin(positives).to_numpy()
            metrics.append((hits.sum()/10, hits.sum()/len(positives),
                            hits @ discounts[:len(ids)] / discounts[:len(positives)].sum()))
        rows.append(["Popularity" if baseline else "TF-IDF", len(metrics),
                     *np.mean(metrics, axis=0), len(recommended)/len(catalog)])
    result = pd.DataFrame(rows, columns=["model", "users", "precision@10", "recall@10",
                                         "NDCG@10", "coverage"])
    result.to_csv(ROOT/"reports/evaluation.csv", index=False)
    print(f"Train {len(train)} | Test {len(test)} | Relevant events {len(relevant)}")
    return result


if __name__ == "__main__":
    from src.preprocessing.data import load
    print(evaluate(*load()).to_string(index=False))
