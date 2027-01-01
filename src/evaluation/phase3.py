"""Chronological validation search and held-out paired comparisons."""
from dataclasses import asdict, replace
from time import perf_counter
import json
import numpy as np
import pandas as pd
import psutil
from threadpoolctl import threadpool_limits
from src.evaluation.phase2 import VALID,CUTOFF,window,load,predict,MODES,OUT
from src.recommendation.hybrid import Hybrid,Settings,DEFAULT,KEYS,CONFIG

METRICS = "P5 P10 R5 R10 NDCG10 HR10 category_diversity creator_diversity novelty".split()
D = 1/np.log2(np.arange(2,12))
A,B = np.triu_indices(10,1)


def evaluate(h,truth,name,cfg=None,cache=None):
    rows,times,union = [],[],set()
    novelty = -np.log2((h.counts+1)/(h.counts.sum()+len(h.ids)))
    for uid,likes in truth.items():
        key = uid if uid in h.cb.users else "NEW"
        start = perf_counter()
        if cfg is None:
            rec = predict(name,h.models[name],key)[0]
            idx = h.ids.get_indexer(rec)
        else:
            pack = cache[uid] if cache is not None else h.candidates(key,cfg.pool)
            idx = h.fuse(pack,cfg)
            rec = h.ids.to_numpy()[idx]
        times.append((perf_counter()-start)*1000)
        assert len(set(rec))==10
        union.update(rec)
        hits = np.array([x in likes for x in rec])
        a,b = hits[:5].sum(),hits.sum()
        rows.append([a/5,b/10,a/len(likes),b/len(likes),hits@D/D[:len(likes)].sum(),b>0,
                     *(np.mean(t[idx[A]]!=t[idx[B]]) for t in (h.categories,h.creators)),
                     novelty[idx].mean()])
    scores = np.array(rows)
    result = dict(model=name,users=len(rows),**dict(zip(METRICS,scores.mean(axis=0))),
                  coverage=len(union)/len(h.ids))
    if cache is None:
        result.update(mean_ms=np.mean(times),p95_ms=np.percentile(times,95),
                      process_rss_MiB=psutil.Process().memory_info().rss/2**20)
    return result,scores


def tune(v,e):
    v,train,truth,_ = window(v,e,VALID,CUTOFF)
    h = Hybrid(v,train)
    cache = {uid:h.candidates(uid if uid in h.cb.users else "NEW",100) for uid in truth}
    trials = []
    def trial(cfg):
        result,_ = evaluate(h,truth,cfg.strategy,cfg,cache)
        trials.append(dict(**result,settings=json.dumps(asdict(cfg))))
        return result["NDCG10"],cfg

    groups = {}
    for mode in ("weighted","rrf","adaptive"):
        options = [Settings(w=w,pool=p,strategy=mode,thresholds=t)
                   for p in (25,100)
                   for w in (DEFAULT,(.60,.18,.12,.07,.03),(.2,.4,.25,.13,.02))
                   for t in ([(5,20,40),(3,15,25),(8,30,45)] if mode=="adaptive" else [(5,20,40)])]
        groups[mode] = max(map(trial,options),key=lambda x:x[0])
    best = max(groups.values(),key=lambda x:x[0])[1]
    diverse = max((trial(replace(best,diversity=d,exploration=x))
                   for d in (.04,.14,.30) for x in (0.,.12)),key=lambda x:x[0])
    optimized = max([*groups.values(),diverse],key=lambda x:x[0])[1]
    configs = dict(fixed=Settings(),rrf=groups["rrf"][1],adaptive=groups["adaptive"][1],
                   optimized=optimized,diverse=diverse[1],unreranked=best)
    pd.DataFrame(trials).to_csv(OUT/"phase_3_validation.csv",index=False)
    CONFIG.write_text(json.dumps(dict(order=KEYS,**{k:asdict(c) for k,c in configs.items()}),indent=2))
    return configs


def intervals(scores):
    rng = np.random.default_rng(7445)
    n = len(scores["optimized"])
    samples = rng.integers(n,size=(3000,n),dtype=np.int32)
    rows = []
    for a,b in [("optimized",k) for k in ("content","item","fixed","als","user")]+[("diverse","unreranked")]:
        for metric in ("NDCG10","P10","R10","HR10","category_diversity"):
            diff = (scores[a]-scores[b])[:,METRICS.index(metric)]
            lo,hi = np.quantile(diff[samples].mean(axis=1),[.025,.975])
            rows.append(dict(model=a,reference=b,metric=metric,delta=diff.mean(),lower=lo,upper=hi))
    pd.DataFrame(rows).to_csv(OUT/"phase_3_bootstrap.csv",index=False)
    return rows


def scenarios(v,train,truth,configs):
    rng = np.random.default_rng(7445)
    users = rng.choice(list(truth),200,replace=False)
    target = {u:truth[u] for u in users}
    mask = train.user_id.isin(users)
    results = []
    for n in (0,3):
        reduced = pd.concat([train[~mask],train[mask].groupby("user_id").tail(n)])
        h = Hybrid(v,reduced)
        for name,cfg in {**dict.fromkeys(MODES),**configs}.items():
            results.append(dict(history=n,**evaluate(h,target,name,cfg)[0]))
    pd.DataFrame(results).to_csv(OUT/"phase_3_scenarios.csv",index=False)
    return results


def run():
    start = perf_counter()
    v,e = load()
    configs = tune(v,e[e.timestamp<CUTOFF])
    print("Locked",configs["optimized"],flush=True)
    v,train,truth,total = window(v,e,CUTOFF)
    h = Hybrid(v,train)
    results,scores = [],{}
    for name,cfg in {**dict.fromkeys(MODES),**configs}.items():
        row,scores[name] = evaluate(h,truth,name,cfg)
        results.append(row)
    frame = pd.DataFrame(results)
    frame.to_csv(OUT/"phase_3_evaluation.csv",index=False)
    print(frame.round(5).to_string(index=False),flush=True)
    stats = dict(config=json.loads(CONFIG.read_text()),training=len(train),testing=total,
                 results=results,paired_95=intervals(scores),scenarios=scenarios(v,train,truth,configs),
                 peak_MiB=psutil.Process().memory_info().peak_wset/2**20,seconds=perf_counter()-start)
    (OUT/"phase_3_summary.json").write_text(json.dumps(stats,indent=2))


if __name__=="__main__":
    with threadpool_limits(1):
        run()
