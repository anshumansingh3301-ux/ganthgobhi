"""Describe topic concentration without changing locked ranking policies."""
import json
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits
from src.evaluation.phase4 import OUT,load,build,START,LOCK,Six,PREVIOUS,Settings


def main():
    v,e=load()
    lock=json.loads(LOCK.read_text())
    f=build(v,e,START,lock)
    cfg=Six(**lock["configs"][lock["semantic_best"]])
    original=Settings(**PREVIOUS["optimized"])
    rows=[]
    for uid in f.h.cb.users:
        pack=f.candidates(uid,cfg.pool)
        prev=f.h.candidates(uid,original.pool)
        for name,idx in [("Phase 3 union",prev[0]),("Phase 3 ranked",f.h.fuse(prev,original)),
                         ("Six union",pack[0]),("Six ranked",f.rank(pack,cfg)),
                         ("High diversity",f.rank(pack,Six(**lock["configs"]["high_diversity"])))]:
            _,counts=np.unique(f.h.categories[idx],return_counts=True)
            rows.append(dict(stage=name,dominant_share=counts.max()/len(idx),categories=len(counts),
                             single_category=int(len(counts)==1),unique_topics=len(set(f.topics[idx]))))
    result=pd.DataFrame(rows).groupby("stage",sort=False).mean()
    print(result.to_string())
    result.to_csv(OUT/"phase_4_concentration.csv")


if __name__=="__main__":
    with threadpool_limits(1):
        main()
