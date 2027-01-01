"""Temporal benchmark. All UTC timestamps are stored as naive UTC."""
import json
from time import perf_counter, process_time
from itertools import product
import psutil
import pandas as pd
import numpy as np
from threadpoolctl import threadpool_limits
from src.preprocessing.data import ROOT, load
from src.evaluation.metrics import CUTOFF
from src.recommendation.engine import Engine
from src.recommendation.collaborative import Collaborative, Weights

OUT = ROOT/"reports"
VALID = pd.Timestamp("2025-07-01")
MODES = ("popularity", "content", "user", "item", "als")


def window(v, e, boundary, end=None):
    catalog = v[v.upload_date < boundary].reset_index(drop=True)
    events = e[e.video_id.isin(catalog.video_id)]
    if end is not None:
        events = events[events.timestamp < end]
    train = events[events.timestamp < boundary]
    test = events[events.timestamp >= boundary]
    positive = test[(test.disliked == 0) & (test.skipped == 0) &
                    ((test.watch_percentage >= 75) | (test.liked == 1) | (test.shared == 1))]
    seen = train.groupby("user_id").video_id.agg(set).to_dict()
    truth = {}
    for uid, rows in positive.groupby("user_id"):
        relevant = set(rows.video_id) - seen.get(uid, set())
        if relevant:
            truth[uid] = relevant
    return catalog, train, truth, len(test)


def fit(mode, v, e, config):
    if mode == "content":
        return Engine(v, e)
    if mode == "popularity":
        scores = e.weight.clip(lower=0).groupby(e.video_id).sum().reindex(v.video_id, fill_value=0)
        return scores.sort_values(ascending=False, kind="stable"), e.groupby("user_id").video_id.agg(set).to_dict()
    args = config.copy()
    model = Collaborative(v, e, Weights(**args.pop("weights", {})))
    return model.fit_als(**args) if mode == "als" else model.fit_knn(mode, **args)


def predict(mode, model, uid):
    if mode == "popularity":
        scores, seen = model
        history = seen.get(uid, set())
        return [vid for vid in scores.index[:10+len(history)] if vid not in history][:10], 10
    key = uid if uid in model.users else "NEW"
    if mode == "content":
        rec = model.get_user_recommendations(key)
        return rec.video_id.tolist(), 0 if rec.method.iloc[0] == "popularity" else 10
    idx, _, used = model.rank(mode, key)
    return model.ids.to_numpy()[idx].tolist(), used


def benchmark(mode, data, config):
    v, e, truth, _ = data
    categories = dict(zip(v.video_id, v.category))
    start = perf_counter()
    model = fit(mode, v, e, config)
    training = perf_counter()-start
    discount = 1/np.log2(np.arange(2, 12))
    rows, catalogue = [], set()
    for uid, relevant in truth.items():
        start = perf_counter()
        rec, used = predict(mode, model, uid)
        ms = (perf_counter()-start)*1000
        catalogue.update(rec)
        hits = np.array([vid in relevant for vid in rec], dtype=float)
        a, b = hits[:5].sum(), hits.sum()
        cats = [categories[x] for x in rec]
        diversity = sum(x != y for i,x in enumerate(cats) for y in cats[:i])/max(1,len(cats)*(len(cats)-1)/2)
        rows.append([a/5,b/10,a/len(relevant),b/len(relevant),
                     hits @ discount[:len(hits)]/discount[:len(relevant)].sum(),
                     b > 0, diversity, ms, used == 0, used < len(rec)])
    names = "P5 P10 R5 R10 NDCG10 HR10 diversity latency_ms fallback any_backfill".split()
    return dict(model=mode, **dict(zip(names, np.mean(rows,axis=0))), coverage=len(catalogue)/len(v),
                train_s=training, sparsity=1-e.drop_duplicates(["user_id","video_id"]).shape[0]/
                (len(v)*e.user_id.nunique()))


def tune(v, history):
    valid = window(v, history, VALID, CUTOFF)
    rows, best = [], {}
    for mode in MODES[2:]:
        candidates = ([dict(dims=d, reg=r) for d,r in product([16,32,64],[.1,1.])]
                      if mode == "als" else
                      [dict(k=k, minimum=m) for k,m in product([10,20,50],[1,2])])
        for params in candidates:
            rows.append(dict(**benchmark(mode, valid, params), config=json.dumps(params)))
        winner = max((x for x in rows if x["model"] == mode), key=lambda x:x["NDCG10"])
        params = json.loads(winner["config"])
        variant = dict(**params, weights=dict(like=2,share=3,completion=5,skip=-1,dislike=-4))
        other = dict(**benchmark(mode, valid, variant), config=json.dumps(variant))
        rows.append(other)
        best[mode] = variant if other["NDCG10"] > winner["NDCG10"] else params
    pd.DataFrame(rows).to_csv(OUT/"phase_2_validation.csv", index=False)
    return best, [len(valid[1]),valid[3],len(valid[2])]


def run():
    start, cpu = perf_counter(), process_time()
    v,e = load()
    with threadpool_limits(1):
        best, counts = tune(v, e[e.timestamp < CUTOFF])
        print("Validation winners", best, flush=True)
        data = window(v,e,CUTOFF)
        results = [benchmark(mode, data, best.get(mode,{})) for mode in MODES]
    df = pd.DataFrame(results)
    df.to_csv(OUT/"phase_2_evaluation.csv",index=False)
    stats = dict(validation_start=str(VALID), test_start=str(CUTOFF), timezone="UTC",
                 validation_train_events_users=counts, train=len(data[1]), test=data[3],
                 eligible_users=len(data[2]), relevant=sum(map(len,data[2].values())),
                 configs=best, results=results, wall_s=perf_counter()-start,
                 cpu_s=process_time()-cpu, peak_working_set_MiB=psutil.Process().memory_info().peak_wset/2**20)
    (OUT/"phase_2_summary.json").write_text(json.dumps(stats, indent=2), encoding="utf8")
    print(df.round(6).to_string(index=False))


if __name__ == "__main__":
    run()
