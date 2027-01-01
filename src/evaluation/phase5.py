"""Prequential next-positive benchmark with frozen catalogue parameters."""
import json,time
from dataclasses import asdict,replace
import numpy as np
import pandas as pd
import psutil
from threadpoolctl import threadpool_limits
from src.preprocessing.data import ROOT,load
from src.behaviour.ranker import Ranker,PHASE5,START
from src.behaviour.features import Policy,DEFAULT,reduce_events,DAY

OUT=ROOT/"reports"
MODES=["optimized","rrf","semantic","session","decay","dynamic","balanced"]
PAIRS=np.triu_indices(10,1)


def catalog(v):
    return {r.video_id:(r.category,r.creator_id,r.duration_seconds) for r in v.itertuples()}


def epoch(dt):
    return int(pd.Timestamp(dt).value//10**9)


def observations(r,sid):
    # Recorded summary signals only. No synthetic impressions, clicks or follows.
    base=dict(sid=sid,vid=r.video_id,ts=epoch(r.timestamp))
    yield dict(**base,kind="progress",seconds=int(r.watch_duration))
    if r.watch_percentage>=99.999: yield dict(**base,kind="completion",seconds=int(r.watch_duration))
    for field,name in [("liked","like"),("disliked","dislike"),("skipped","skip"),("shared","share")]:
        if getattr(r,field): yield dict(**base,kind=name,seconds=int(r.watch_duration) if name=="skip" else 0)


def positive(r):
    return bool(not r.skipped and not r.disliked and (r.watch_percentage>=75 or r.liked or r.shared))


def replay(ranker,train,stream,policy,users,modes=MODES):
    cat=catalog(ranker.h.v)
    novelty=-np.log2((ranker.h.counts+1)/(ranker.h.counts.sum()+len(ranker.ids)))
    records=[]
    trainsets=train.groupby("user_id").video_id.agg(set).to_dict()
    for uid in users:
        key=uid if uid in ranker.h.cb.users else "NEW"
        packs=ranker.packs(key)
        prior=ranker.prior(packs) if key!="NEW" else None
        exclude=set(ranker.ids.get_indexer(list(trainsets.get(uid,set()))))
        history=[]
        for r in stream[stream.user_id==uid].sort_values("timestamp").itertuples():
            ts=epoch(r.timestamp)
            sid=str(ts//(7*DAY))
            now=time.perf_counter()
            state=reduce_events(history,cat,ts,sid,policy=policy)
            features=ranker.signals(state)
            common=(time.perf_counter()-now)*1000
            blocked=list(exclude)
            predictions={}
            for name in modes:
                tic=time.perf_counter()
                if name in MODES[:3]:
                    idx=ranker.baseline(packs,name,blocked)
                    overhead=0
                else:
                    score=ranker.score(state,features,name,prior)
                    score[blocked]=-np.inf
                    idx=ranker.rank(score,name=="balanced")
                    overhead=common
                predictions[name]=(idx,overhead+1000*(time.perf_counter()-tic))
                assert len(set(idx))==10 and exclude.isdisjoint(idx)
            # Observe the target only after ALL rankings have been produced.
            target=ranker.ids.get_loc(r.video_id)
            for name,(idx,latency) in predictions.items():
                hit=np.where(idx==target)[0]
                a,b=PAIRS
                records.append(dict(user=uid,model=name,eligible=positive(r),hit=int(len(hit)>0),
                     ndcg=1/np.log2(hit[0]+2) if len(hit) else 0,
                     category=np.mean(ranker.cat[idx[a]]!=ranker.cat[idx[b]]),
                     creator=np.mean(ranker.creator[idx[a]]!=ranker.creator[idx[b]]),
                     novelty=novelty[idx].mean(),latency=latency,ids=idx))
            history.extend(observations(r,sid))
            exclude.add(target)
    return pd.DataFrame(records)


def summary(frame):
    rows=[]
    for name,g in frame.groupby("model",sort=False):
        p=g[g.eligible]
        hit=p.hit.mean()
        rows.append(dict(model=name,users=g.user.nunique(),requests=len(g),positives=len(p),
                         precision10=hit/10,recall10=hit,ndcg10=p.ndcg.mean(),hit10=hit,
                         category_diversity=g.category.mean(),creator_diversity=g.creator.mean(),
                         novelty=g.novelty.mean(),coverage=len(set(np.concatenate(g.ids.tolist())))/5000,
                         latency_ms=g.latency.mean(),p95_ms=g.latency.quantile(.95)))
    return rows


def bootstrap(frame):
    p=frame[frame.eligible]
    means=p.pivot_table(index="user",columns="model",values="ndcg")
    counts=p[p.model=="dynamic"].groupby("user").size().reindex(means.index).to_numpy()
    idx=np.random.default_rng(502).integers(len(means),size=(2500,len(means)))
    rows=[]
    for mode in MODES:
        if mode=="dynamic":continue
        delta=(means.dynamic-means[mode]).to_numpy()
        dist=(delta*counts)[idx].sum(1)/counts[idx].sum(1)
        lo,hi=np.quantile(dist,[.025,.975])
        rows.append(dict(reference=mode,dynamic_delta=np.average(delta,weights=counts),lo=lo,hi=hi))
    return rows


def tune(v,e):
    cut=pd.Timestamp("2025-07-01")
    tr=e[e.timestamp<cut]
    stream=e[(e.timestamp>=cut)&(e.timestamp<pd.Timestamp("2025-10-01"))]
    users=np.random.default_rng(505).choice(sorted(stream.user_id.unique()),40,replace=False)
    base=Policy()
    r=Ranker(v,tr,cut,base)
    rows=[]
    for w in [DEFAULT,dict(DEFAULT,watch=4,like=2,share=3,skip=-2,dislike=-4)]:
        for mix,half in [((.3,.3,.4),(.25,3,90)),((.5,.3,.2),(.5,2,45)),((.15,.25,.6),(1,5,120))]:
            p=replace(base,mix=mix,weights=w,half=half)
            row=summary(replay(r,tr,stream,p,users,["dynamic"]))[0]
            rows.append(dict(**row,policy=json.dumps(asdict(p))))
    pd.DataFrame(rows).to_csv(OUT/"phase_5_validation.csv",index=False)
    winner=max(rows,key=lambda x:x["ndcg10"])
    PHASE5.write_text(winner["policy"])
    print("Frozen",winner,flush=True)
    return Policy(**json.loads(winner["policy"]))


def cold(v,e,stream,users,policy):
    # Hide selected users from all learned artefacts, then replay their prefixes.
    r=Ranker(v,e[~e.user_id.isin(users)],START,policy)
    rows=[]
    cat=catalog(v)
    for uid in users:
        history=list(e[e.user_id==uid].itertuples())
        pos=set(x.video_id for x in stream[stream.user_id==uid].itertuples() if positive(x))
        if not pos: continue
        for count in (0,1,3,5,10,50):
            prefix=history[-count:] if count else []
            events=[ev for x in prefix for ev in observations(x,str(epoch(x.timestamp)//(7*DAY)))]
            state=reduce_events(events,cat,epoch(START),"current",policy=policy)
            idx=r.rank(r.score(state,r.signals(state)))
            hits=np.array([vid in pos for vid in r.ids[idx]])
            discount=1/np.log2(np.arange(2,12))
            rows.append(dict(history=count,precision10=hits.sum()/10,recall10=hits.sum()/len(pos),
                             hit10=int(hits.any()),ndcg10=hits@discount/discount[:len(pos)].sum()))
    return pd.DataFrame(rows).groupby("history").mean().reset_index()


def drift(r,e):
    """Separate scripted stress probe of established gaming-heavy histories."""
    selected=e[e.weight>0].groupby(["user_id","category"]).weight.sum().unstack(fill_value=0)
    users=selected.index[selected.idxmax(axis=1)=="Gaming"][:20]
    cat=catalog(r.h.v)
    rows=[]
    for uid in users:
        seen=set(r.ids.get_indexer(e[e.user_id==uid].video_id))
        packs=r.packs(uid)
        prior=r.prior(packs)
        sequence=[]
        for i in range(5):
            for category in ("Technology","Gaming"):
                ix=[j for j in r.bycat[category] if j not in seen][i*40]
                sequence.append(ix)
        history=[]
        for step in range(11):
            ts=epoch(START)+step*2000
            state=reduce_events(history,cat,ts,"drift",policy=r.policy)
            signals=r.signals(state)
            for mode in MODES:
                if mode in MODES[:3]:
                    idx=r.baseline(packs,mode,list(seen))
                else:
                    scores=r.score(state,signals,mode,prior)
                    scores[list(seen)]=-np.inf
                    idx=r.rank(scores,mode=="balanced")
                rows.append(dict(model=mode,user=uid,step=step,tech=int((r.cat[idx]=="Technology").sum())))
            if step==10: break
            ix=sequence[step]
            seen.add(ix)
            vid=r.ids[ix]
            base=dict(vid=vid,sid="drift",ts=ts)
            if step%2==0:
                history.extend([dict(**base,kind="completion",seconds=cat[vid][2]),dict(**base,kind="like")])
            else:
                history.append(dict(**base,kind="skip",seconds=3))
    df=pd.DataFrame(rows)
    df.groupby(["model","step"]).tech.mean().to_csv(OUT/"phase_5_drift.csv")
    out=[]
    for name,g in df.groupby("model"):
        first=g[(g.tech>=6)&(g.step>0)].groupby("user").step.min()
        entry=g[(g.tech>=1)&(g.step>0)].groupby("user").step.min()
        out.append(dict(model=name,users=len(users),adapted=len(first),any_tech=len(entry),
                        median_steps_to_first=float(entry.median()) if len(entry) else None,
                        median_steps=float(first.median()) if len(first) else None,
                        mean_final_tech=g[g.step==10].tech.mean()))
    pd.DataFrame(out).to_csv(OUT/"phase_5_adaptation_speed.csv",index=False)
    return out


def run():
    v,e=load()
    p=tune(v,e)
    stream=pd.read_csv(OUT/"phase_4_future_synthetic.csv",parse_dates=["timestamp"])
    users=np.random.default_rng(551).choice(sorted(stream.user_id.unique()),100,replace=False)
    r=Ranker(v,e,START,p)
    frame=replay(r,e,stream,p,users)
    rows=summary(frame)
    ci=bootstrap(frame)
    pd.DataFrame(rows).to_csv(OUT/"phase_5_evaluation.csv",index=False)
    pd.DataFrame(ci).to_csv(OUT/"phase_5_bootstrap.csv",index=False)
    print(pd.DataFrame(rows).round(6).to_string(index=False),flush=True)
    groups=cold(v,e,stream,users,p)
    groups.to_csv(OUT/"phase_5_cold.csv",index=False)
    print(groups)
    from src.behaviour.demo import experiment
    demo=experiment(r)
    adaptation=drift(r,e)
    result=dict(adaptation=adaptation,validation_selection=asdict(p),models=rows,bootstrap=ci,cold=groups.to_dict("records"),
                behavioural_demo=demo,peak_process_MiB=psutil.Process().memory_info().peak_wset/2**20)
    (OUT/"phase_5_summary.json").write_text(json.dumps(result,indent=2))


if __name__=="__main__":
    with threadpool_limits(1):
        run()

