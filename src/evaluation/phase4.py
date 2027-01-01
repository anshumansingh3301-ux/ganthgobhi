"""Select on July–September only. Separate the reused and new evaluation windows."""
import json
from dataclasses import asdict,replace
from time import perf_counter
import numpy as np
import pandas as pd
import psutil
from threadpoolctl import threadpool_limits
from src.evaluation.phase2 import VALID,CUTOFF,window,load,predict,OUT
from src.evaluation.phase3 import METRICS,A,B,D
from src.evaluation.future4 import future,START,LOCK
from src.recommendation.hybrid import Hybrid,Settings,CONFIG
from src.recommendation.semantic import Semantic
from src.recommendation.embeddings import vectors
from src.recommendation.neural_fusion import Six,INITIAL,SIGNALS,NeuralFusion

NAMES=METRICS+["semantic_diversity"]
PREVIOUS=json.loads(CONFIG.read_text())
BASE=["content","item","optimized","rrf","semantic"]


def measure(f,truth,name,cfg=None,cache=None):
    h,s=f.h,f.sem
    novelty=-np.log2((h.counts+1)/(h.counts.sum()+len(h.ids)))
    rows,times,unique=[],[],set()
    s.profiles.clear()
    for uid,pos in truth.items():
        u=uid if uid in h.cb.users else "NEW"
        start=perf_counter()
        if name in ("content","item"):
            idx=h.ids.get_indexer(predict(name,h.models[name],u)[0])
        elif name in ("optimized","rrf"):
            setting=Settings(**PREVIOUS[name])
            idx=h.fuse(h.candidates(u,setting.pool),setting)
        elif name=="semantic":
            values=s.scores(u)
            values[s.history.get(u,([],))[0]]=-np.inf
            idx=np.argsort(-values,kind="stable")[:10]
        else:
            pack=cache[uid] if cache is not None else f.candidates(u,cfg.pool)
            idx=f.rank(pack,cfg)
        times.append((perf_counter()-start)*1000)
        assert len(set(idx))==10 and not set(idx).intersection(s.history.get(u,([],))[0])
        unique.update(idx)
        hits=np.array([x in pos for x in h.ids.to_numpy()[idx]])
        a,b=hits[:5].sum(),hits.sum()
        z=s.x[idx]
        rows.append([a/5,b/10,a/len(pos),b/len(pos),hits@D/D[:len(pos)].sum(),b>0,
                     *(np.mean(t[idx[A]]!=t[idx[B]]) for t in (h.categories,h.creators)),
                     novelty[idx].mean(),1-(z@z.T)[A,B].mean()])
    scores=np.array(rows)
    result=dict(model=name,users=len(rows),**dict(zip(NAMES,scores.mean(0))),coverage=len(unique)/len(h.ids))
    if cache is None:
        result.update(mean_ms=np.mean(times),p95_ms=np.percentile(times,95),rss_MiB=psutil.Process().memory_info().rss/2**20)
    return result,scores


def select(v,e):
    v,train,truth,_=window(v,e,VALID,CUTOFF)
    h=Hybrid(v,train)
    tests=[]
    for key in ("en","multi"):
        for fields in ("full","short"):
            x,_=vectors(v,key,fields)
            for multi in (False,True):
                s=Semantic(v,train,x,key,VALID,multi)
                row,_=measure(NeuralFusion(h,s),truth,"semantic")
                tests.append(dict(**row,key=key,fields=fields,multi=multi))
    pd.DataFrame(tests).to_csv(OUT/"phase_4_metadata.csv",index=False)
    best=max(tests,key=lambda r:r["NDCG10"])
    key,fields,multi=best["key"],best["fields"],best["multi"]
    print("Embedding choice",key,fields,multi,flush=True)
    f=NeuralFusion(h,Semantic(v,train,vectors(v,key,fields)[0],key,VALID,multi))
    cache={u:f.candidates(u) for u in truth}
    rows=[measure(f,truth,k)[0] for k in ("optimized","rrf")]
    def trial(cfg,label):
        row,_=measure(f,truth,label,cfg,cache)
        rows.append(dict(**row,settings=json.dumps(asdict(cfg))))
        return row["NDCG10"],cfg
    wins={}
    for strategy in ("weighted","adaptive","rrf"):
        trials=[trial(Six(weights=w,strategy=strategy,pool=p),"six_"+strategy)
                for p in (25,100) for w in (INITIAL,(.1,.32,.26,.18,.1,.04),(.4,.2,.2,.1,.08,.02))]
        wins[strategy]=max(trials,key=lambda pair:pair[0])
    base=max(wins.values(),key=lambda pair:pair[0])[1]
    configs={"six_"+k:pair[1] for k,pair in wins.items()}
    configs["initial"]=Six()
    configs["balanced"]=replace(base,penalty=.12,cap=7,explore=.02,floor=.30)
    configs["high_diversity"]=replace(base,penalty=.32,cap=4,explore=.05,floor=.22)
    configs["new_content"]=replace(base,penalty=.12,cap=6,explore=.22,floor=.25)
    for k in ("balanced","high_diversity","new_content"):
        trial(configs[k],k)
    winner=max(rows,key=lambda r:r["NDCG10"])["model"]
    pd.DataFrame(rows).to_csv(OUT/"phase_4_validation.csv",index=False)
    lock=dict(frozen=True,selection="validation NDCG10",key=key,fields=fields,multi=multi,order=SIGNALS,
              winner=winner,semantic_best="six_"+base.strategy,configs={k:asdict(c) for k,c in configs.items()})
    LOCK.write_text(json.dumps(lock,indent=2))
    print("Locked",winner,flush=True)
    return lock


def paired(results,period,chosen):
    rng=np.random.default_rng(7445)
    n=len(results["optimized"])
    samples=rng.integers(n,size=(2500,n),dtype=np.int32)
    rows=[]
    for a,b in [(chosen,"optimized"),(chosen,"rrf"),("balanced",chosen),("high_diversity",chosen),("semantic","content")]:
        for metric in ("NDCG10","P10","HR10","category_diversity","semantic_diversity"):
            diff=(results[a]-results[b])[:,NAMES.index(metric)]
            lo,hi=np.quantile(diff[samples].mean(axis=1),[.025,.975])
            rows.append(dict(period=period,model=a,reference=b,metric=metric,delta=diff.mean(),low=lo,high=hi))
    return rows


def build(v,e,when,lock):
    x,_=vectors(v,lock["key"],lock["fields"])
    return NeuralFusion(Hybrid(v,e),Semantic(v,e,x,lock["key"],when,lock["multi"]))


def run():
    start=perf_counter()
    v,e=load()
    lock=select(v,e[e.timestamp<CUTOFF])
    new=future(v,e)
    new.to_csv(OUT/"phase_4_future_synthetic.csv",index=False)
    results,ci,stress=[],[],[]
    for period,data,cut in [("historical",e,CUTOFF),("fresh",pd.concat([e,new]),START)]:
        cat,train,truth,_=window(v,data,cut)
        f=build(cat,train,cut,lock)
        scores={}
        configs={**dict.fromkeys(BASE),**{k:Six(**d) for k,d in lock["configs"].items()}}
        for k,cfg in configs.items():
            row,scores[k]=measure(f,truth,k,cfg)
            results.append(dict(period=period,**row))
            print(period,k,round(row["NDCG10"],6),flush=True)
        ci.extend(paired(scores,period,lock["semantic_best"]))
        if period=="fresh":
            users=np.random.default_rng(7445).choice(list(truth),200,replace=False)
            mask=train.user_id.isin(users)
            for events in (0,3):
                history=pd.concat([train[~mask],train[mask].groupby("user_id").tail(events)])
                sf=build(cat,history,cut,lock)
                for k,cfg in configs.items():
                    row,_=measure(sf,{u:truth[u] for u in users},k,cfg)
                    stress.append(dict(events=events,**row))
    for key,rows in [("evaluation",results),("bootstrap",ci),("cold",stress)]:
        pd.DataFrame(rows).to_csv(OUT/f"phase_4_{key}.csv",index=False)
    summary=dict(selection=lock,results=results,intervals=ci,cold=stress,future_seed=409172,
                 ranking_process_peak_MiB=psutil.Process().memory_info().peak_wset/2**20,
                 elapsed_s=perf_counter()-start,devices=[json.loads((OUT/f"phase_4_device_{k}.json").read_text()) for k in ("en","multi")])
    (OUT/"phase_4_summary.json").write_text(json.dumps(summary,indent=2))


if __name__=="__main__":
    with threadpool_limits(1):
        run()
