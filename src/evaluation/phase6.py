"""Chronological cross-fitting, candidate recall, full-pool evaluation and offline arms."""
from time import perf_counter
from hashlib import sha256
import json,gc
import numpy as np
import pandas as pd
import psutil
from threadpoolctl import threadpool_limits
from src.preprocessing.data import load,ROOT
from src.ranking.engine import (Snapshot,Model,POOLS,MODELS,OUT,CFG,sample,LABELS)
from src.ranking.future6 import future,START
from src.evaluation.phase5 import observations,catalog,epoch
from src.behaviour.features import reduce_events

MODEL=ROOT/"models/rank6"
FOLDS=["2025-07-01","2025-10-01","2026-01-01"]
SEED=603
A,B=np.triu_indices(10,1)
DISC=1/np.log2(np.arange(2,12))


def inputs():
    v,e=load()
    q=pd.read_csv(OUT/"phase_4_future_synthetic.csv",parse_dates=["timestamp"])
    return v,pd.concat([e,q],ignore_index=True).sort_values("timestamp")


def targets(s,e,end):
    period=e[(e.timestamp>=s.cut)&(e.timestamp<pd.Timestamp(end))&e.video_id.isin(s.ids)]
    return {uid:{s.ids.get_loc(r["video_id"]):r for r in g.to_dict("records")}
            for uid,g in period.groupby("user_id")}


def positives(outcomes):
    return {j for j,r in outcomes.items() if not (r["skipped"] or r["disliked"]) and
            (r["liked"] or r["shared"] or r["watch_percentage"]>=75)}


def training(v,e,grades=LABELS,unknown_limit=40):
    rng=np.random.default_rng(SEED)
    frames,labels,groups,audit=[],[],[],[]
    for start,end in zip(FOLDS,FOLDS[1:]):
        s=Snapshot(v,e,start)
        target=targets(s,e,end)
        count=0
        for uid in sorted(target):
            if uid not in s.hist: continue
            pack=s.candidates(uid)
            take,y=sample(pack[0],target[uid],rng,limit=unknown_limit,labels=grades)
            if len(y)<2 or grades['positive'] not in y or y.min()==grades['positive']: continue
            frames.append(s.features(uid,pack).iloc[take])
            labels.append(y)
            groups.append(len(y))
            count+=1
        audit.append(dict(cutoff=start,label_end=end,queries=count,last_event=str(e[e.timestamp<s.cut].timestamp.max())))
        print(audit[-1],flush=True)
        del s
    x=pd.concat(frames,ignore_index=True)
    y=np.concatenate(labels)
    return x,y,groups,audit


def metrics(rank,pos,s):
    hits=np.array([int(i in pos) for i in rank])
    result={}
    for k in (5,10):
        total=hits[:k].sum()
        result.update({f"P{k}":total/k,f"R{k}":total/len(pos),
                       f"NDCG{k}":hits[:k]@DISC[:k]/DISC[:min(k,len(pos))].sum()})
    z=s.r.emb[rank]
    return dict(**result,MRR=1/(1+hits.argmax()) if hits.any() else 0.,HR10=float(hits.any()),
                category_diversity=np.mean(s.cat[rank[A]]!=s.cat[rank[B]]),
                creator_diversity=np.mean(s.creator[rank[A]]!=s.creator[rank[B]]),
                semantic_diversity=float(1-(z@z.T)[A,B].mean()),novelty=s.novelty[rank].mean())


def evaluate(s,e,end,model,users,pool,validation=False):
    target=targets(s,e,end)
    history=e[e.timestamp<s.cut].groupby("user_id")
    cat=catalog(s.v)
    rows,recalls,percat=[],[],[]
    example=None
    for uid in users:
        pos=positives(target.get(uid,{}))
        if not pos: continue
        key=uid if uid in s.hist else "NEW"
        ids,w,*_=s.history(key)
        pos-=set(ids)
        if not pos:continue
        start=perf_counter()
        pack=s.candidates(key)
        retrieve=1000*(perf_counter()-start)
        for size in POOLS:
            recalls.append(dict(user=uid,pool=size,recall=len(pos&set(pack[0][:size]))/len(pos)))
        start=perf_counter()
        features=s.features(key,pack)
        elapsed=1000*(perf_counter()-start)
        if validation:
            for k in POOLS:
                idx=pack[0][:k]
                rank=idx[np.argsort(-model.score(features.iloc[:k]),kind="stable")[:10]]
                rows.append(dict(user=uid,pool=k,**metrics(rank,pos,s)))
            continue
        idx=pack[0][:pool]
        x=features.iloc[:pool]
        tic=perf_counter()
        pred=model.score(x)
        inference=1000*(perf_counter()-tic)
        recent=s.cat[ids[w>0]]
        for mode in MODELS:
            tic=perf_counter()
            latency=retrieve
            if mode in pack[3]:
                rank=pack[3][mode]
            elif mode=="behaviour":
                events=[ev for r in history.get_group(uid).itertuples() for ev in observations(r,str(r.timestamp.date()))]
                state=reduce_events(events,cat,epoch(s.cut),"current",policy=s.r.policy)
                prior=s.r.prior(s.r.packs(uid))
                score=s.r.score(state,s.r.signals(state),"dynamic",prior)
                score[ids]=-np.inf
                rank=s.r.rank(score)
            elif mode=="logistic":
                rank=idx[np.argsort(-model.score(x,True),kind="stable")[:10]]
                latency+=elapsed
            else:
                selected,adj=s.adjusted(idx,pred,mode,recent)
                rank=idx[selected]
                latency+=elapsed+inference
                if mode=="balanced" and example is None:
                    j=selected[0]
                    example=dict(user=uid,video=s.ids[idx[j]],title=s.v.title.iat[idx[j]],raw=float(pred[j]),
                                 adjustment=float(adj[0]-pred[j]),final=float(adj[0]),contributions=model.explain(x,j))
            latency+=1000*(perf_counter()-tic)
            assert len(set(rank))==10 and set(ids).isdisjoint(rank)
            group="0-49" if len(ids)<50 else "50-63" if len(ids)<64 else "64+"
            rows.append(dict(user=uid,model=mode,history=group,ms=latency,ids=rank,
                             candidate_recall=len(pos&set(idx))/len(pos),**metrics(rank,pos,s)))
            for j in pos:
                percat.append((mode,s.names[s.cat[j]],int(j in rank)))
    if validation:return pd.DataFrame(rows)
    (OUT/"phase_6_explanation.json").write_text(json.dumps(example,indent=2))
    pd.DataFrame(percat,columns=["model","category","hit"]).groupby(["model","category"]).hit.agg(["mean","size"]).to_csv(OUT/"phase_6_categories.csv")
    pd.DataFrame(recalls).groupby("pool").recall.mean().to_csv(OUT/"phase_6_candidates.csv")
    return pd.DataFrame(rows)


def assignment(uid,experiment="offline6",seed=SEED):
    return int(sha256(f"{experiment}|{seed}|{uid}".encode()).hexdigest(),16)%2


def compare(frame,control="rrf",experiment="offline6",seed=SEED):
    table=frame.pivot(index="user",columns="model",values="NDCG10")
    rng=np.random.default_rng(seed)
    ix=rng.integers(len(table),size=(2000,len(table)))
    out=[]
    for k in table:
        if k==control:continue
        key=experiment+"-"+k
        arm=np.array([assignment(u,key,seed) for u in table.index])
        a=table[control].to_numpy()[arm==0]
        b=table[k].to_numpy()[arm==1]
        delta=(table[k]-table[control]).to_numpy()
        lo,hi=np.quantile(delta[ix].mean(1),[.025,.975])
        split=rng.choice(b,(2000,len(b))).mean(1)-rng.choice(a,(2000,len(a))).mean(1)
        l,h=np.quantile(split,[.025,.975])
        out.append(dict(experiment=key,seed=seed,control=control,variant=k,control_n=len(a),variant_n=len(b),
                        control_mean=a.mean(),variant_mean=b.mean(),ab_delta=b.mean()-a.mean(),ab_lo=l,ab_hi=h,
                        paired_delta=delta.mean(),paired_lo=lo,paired_hi=hi))
    return pd.DataFrame(out)


def cold(v,train,test,users,model,pool):
    records=[]
    prior=train[~train.user_id.isin(users)]
    for n in [0,1,3,5,10]:
        sub=pd.concat([prior,train[train.user_id.isin(users)].groupby("user_id").tail(n)])
        s=Snapshot(v,sub,START)
        targets_by_uid=targets(s,test,"2026-07-01")
        for uid in users:
            pos=positives(targets_by_uid[uid])
            if not pos:continue
            key=uid if n else "NEW"
            pack=s.candidates(key)
            idx=pack[0][:pool]
            pred=model.score(s.features(key,pack).iloc[:pool])
            rank=idx[np.argsort(-pred,kind="stable")[:10]]
            records.append(dict(history=n,candidate_recall=len(set(idx)&pos)/len(pos),**metrics(rank,pos,s)))
    return pd.DataFrame(records).groupby("history").mean()


def run(grades=LABELS,unknown_limit=40):
    if (set(grades)!=set(LABELS) or not all(type(i)==int and 0<=i<31 for i in grades.values())
        or not grades["negative"]<grades["unknown"]<grades["observed"]<grades["positive"]
        or not grades["negative"]<=grades["ignored"]<grades["observed"] or unknown_limit<1):
        raise ValueError("Invalid relevance grades or sample size")
    v,e=inputs()
    x,y,groups,audit=training(v,e,grades,unknown_limit)
    val=Snapshot(v,e,FOLDS[-1])
    uids=np.random.default_rng(SEED).permutation(sorted(val.hist))
    trials=[]
    for trees in (30,70):
        m=Model().fit(x,y,groups,trees,grades)
        scores=evaluate(val,e,START,m,uids[:200],500,True)
        trials.append(scores.groupby("pool").mean(numeric_only=True).reset_index().assign(trees=trees))
    df=pd.concat(trials,ignore_index=True)
    df.to_csv(OUT/"phase_6_validation.csv",index=False)
    best=df.loc[df.NDCG10.idxmax()]
    pool=int(best.pool)
    m=Model().fit(x,y,groups,int(best.trees),grades)
    m.save(MODEL)
    config=dict(frozen=True,seed=SEED,pool=pool,trees=int(best.trees),validation_ndcg=best.NDCG10,
                folds=audit,labels=grades,unknown_per_query=unknown_limit,rows=len(y),label_counts=np.bincount(y).tolist(),
                holdout_seed=614037,control="rrf",default="phase3 optimized unchanged")
    CFG.write_text(json.dumps(config,indent=2))
    print(config,flush=True)
    pd.DataFrame(dict(feature=m.columns,gain=m.tree.feature_importance("gain"))).sort_values("gain",ascending=False).to_csv(OUT/"phase_6_importance.csv",index=False)
    del x,val
    gc.collect()
    test=future(v,e)
    test.to_csv(OUT/"phase_6_synthetic_holdout.csv",index=False)
    s=Snapshot(v,e,START)
    frame=evaluate(s,pd.concat([e,test]),"2026-07-01",m,uids[200:600],pool)
    frame.drop(columns="ids").to_csv(OUT/"phase_6_user_metrics.csv",index=False)
    out=[]
    for name,g in frame.groupby("model",sort=False):
        out.append(dict(model=name,users=len(g),**g.mean(numeric_only=True).to_dict(),
                        coverage=len(set(np.concatenate(g.ids.tolist())))/len(v),p95_ms=g.ms.quantile(.95)))
    pd.DataFrame(out).to_csv(OUT/"phase_6_evaluation.csv",index=False)
    print(pd.DataFrame(out)[["model","NDCG10","HR10","category_diversity"]],flush=True)
    frame.groupby(["model","history"]).mean(numeric_only=True).to_csv(OUT/"phase_6_history.csv")
    ab=compare(frame)
    ab.to_csv(OUT/"phase_6_ab.csv",index=False)
    cold_results=cold(v,e,test,uids[600:700],m,pool)
    cold_results.to_csv(OUT/"phase_6_cold.csv")
    summary=dict(config=config,results=out,offline_ab=ab.to_dict("records"),cold=cold_results.reset_index().to_dict("records"),
                 peak_MiB=psutil.Process().memory_info().peak_wset/2**20)
    (OUT/"phase_6_summary.json").write_text(json.dumps(summary,indent=2))


if __name__=="__main__":
    with threadpool_limits(1):
        run()
