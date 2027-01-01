"""Post-freeze diagnostics, no model tuning."""
import pandas as pd
import numpy as np
import json
from threadpoolctl import threadpool_limits
from src.evaluation.phase6 import (START,inputs,MODEL,Snapshot,Model,OUT,CFG,metrics,targets,positives,compare)


def read(name):
    return pd.read_csv(OUT/f"phase_6_{name}.csv")


def run():
    s=Snapshot(*inputs(),START)
    m=Model.load(MODEL)
    config=json.loads(CFG.read_text())
    truth=read("synthetic_holdout")
    truth.timestamp=pd.to_datetime(truth.timestamp)
    labels=targets(s,truth,"2026-07-01")
    users=read("user_metrics")
    records=[]
    for uid in users.user.unique():
        pack=s.candidates(uid,config["pool"])
        idx=pack[0]
        scores=m.score(s.features(uid,pack))
        ids,w,*_=s.history(uid)
        for mode in ["semantic_mmr","creator","category","repeat","mmr","explore"]:
            selected,_=s.adjusted(idx,scores,mode,s.cat[ids[w>0]])
            records.append(dict(user=uid,model=mode,**metrics(idx[selected],positives(labels[uid]),s)))
    more=pd.DataFrame(records)
    more.groupby("model").mean(numeric_only=True).to_csv(OUT/"phase_6_controls.csv")
    combined=pd.concat([users,more])
    compare(combined,"optimized","diagnostic").to_csv(OUT/"phase_6_vs_optimized.csv",index=False)
    intervals=[]
    rng=np.random.default_rng(config["seed"])
    for name,g in combined.groupby("model"):
        ix=rng.integers(len(g),size=(2000,len(g)))
        for metric in ["HR10","NDCG10","P5","P10","R5","R10","MRR","category_diversity","candidate_recall"]:
            if g[metric].isna().any():continue
            lo,hi=np.quantile(g[metric].to_numpy()[ix].mean(1),[.025,.975])
            intervals.append(dict(model=name,metric=metric,lo=lo,hi=hi))
    pd.DataFrame(intervals).to_csv(OUT/"phase_6_intervals.csv",index=False)


if __name__=="__main__":
    with threadpool_limits(1):run()
