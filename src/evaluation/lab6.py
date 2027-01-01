"""Isolated workloads. No access to personal databases."""
import json,time,tempfile
from pathlib import Path
import numpy as np
import pandas as pd
import psutil
from threadpoolctl import threadpool_limits
from src.evaluation.phase6 import inputs, Snapshot, Model, MODEL, START, OUT, CFG, load
from src.behaviour.store import Store
from src.ranking.engine import drift,SENS


def database():
    v,_=load()
    rows=[]
    for n in (10,100,1000,10000):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"bench.sqlite"
            db=Store(v,path)
            try:
                t=time.time()-30000
                db.create(uid="B")
                sid=db.start("B",t)
                db.batch("B",sid,[dict(kind="progress",seconds=1,vid=v.video_id.iat[i%len(v)],ts=t+i+1) for i in range(n)])
                db.state("B",sid)
                for full in (False,True):
                    db.full_writes=full
                    samples=[]
                    for i in range(10):
                        start=time.perf_counter()
                        db.record("B",sid,"click",v.video_id.iat[i])
                        samples.append(1000*(time.perf_counter()-start))
                    now=time.time()
                    expected=db.state("B",sid,now)
                    db.rebuild("B")
                    assert expected==db.state("B",sid,now)
                    rows.append(dict(history=n,write="rebuild" if full else "incremental",
                        mean_ms=np.mean(samples),p95_ms=np.percentile(samples,95),
                        rss_MiB=psutil.Process().memory_info().rss/2**20,verified=True))
            finally:
                db.engine.dispose()
    return pd.DataFrame(rows)


def bandits(runs=40,seed=603):
    rows=[]
    for trial in range(runs):
        rng=np.random.default_rng(seed+trial)
        # 20 original and 10 arriving items. Common random numbers across policies.
        cat=np.arange(30)%10
        p=rng.uniform(.08,.28,30)
        prior=trial%10
        target=(prior+3)%10
        probs=p+(.55*(cat==np.where(np.arange(400)<200,prior,target)[:,None]))
        rewards=rng.random(probs.shape)<probs
        for name in ["greedy","epsilon","ucb","thompson"]:
            rand=np.random.default_rng(seed+trial)
            hits=np.zeros(30)
            count=hits.copy()
            choices=[]
            cost=0.
            for t in range(400):
                n=20 if t<200 else 30
                mu=(1+hits)/(2+count)
                if name=="epsilon" and rand.random()<.12:j=rand.integers(n)
                elif name=="ucb":j=np.argmax((mu+np.sqrt(2*np.log(t+2)/(count+1)))[:n])
                elif name=="thompson":j=np.argmax(rand.beta(1+hits,1+count-hits)[:n])
                else:j=np.argmax(mu[:n])
                count[j]+=1
                hits[j]+=rewards[t,j]
                choices.append(cat[j])
                cost+=max(probs[t,:n])-probs[t,j]
            streak=np.convolve(np.array(choices[200:])==target,np.ones(10),"valid")
            adapted=np.flatnonzero(streak>=6)
            rows.append(dict(policy=name,trial=trial,reward=hits.sum(),new_items=(count[20:]>0).sum(),
                             coverage=len(set(choices))/10,regret=cost,adapted=int(bool(len(adapted))),
                             steps=10+adapted[0] if len(adapted) else 201))
    return pd.DataFrame(rows)


def timeline(include_titles=False):
    s=Snapshot(*inputs(),START)
    m=Model.load(MODEL)
    pool=json.loads(CFG.read_text())["pool"]
    rows=[]
    rng=np.random.default_rng(603)
    for source,target in [("Gaming","Technology"),("Technology","Finance"),("Comedy","Education"),
                          ("Gaming","Daily Vlogs"),("Gaming","mixed"),("Gaming","temporary"),("Gaming","return")]:
        a=s.names.get_loc(source)
        b=s.names.get_loc("Technology" if target in ("mixed","temporary","return") else target)
        def affinity(uid):
            ids,w,*_=s.history(uid)
            return np.sum((s.cat[ids]==a)&(w>0))
        uid=max(s.hist,key=affinity)
        orig=s.history(uid)
        pools={k:list(rng.permutation(np.setdiff1d(np.flatnonzero(s.cat==k),orig[0]))) for k in (a,b)}
        # Establish a controlled prior, then introduce only the observed prefix.
        seq=[a]*40+([b]*18 if target=="return" else [])
        first={k:None for k in SENS}
        for i in range(-len(seq)+1,51):
            if i<=0:k=seq[i-1]
            elif target=="return" or target=="temporary" and i>1 or target=="mixed" and i%2==0:k=a
            else:k=b
            j=pools[k].pop()
            ids,w,days,pct,skip=s.history(uid)
            s.hist[uid]=np.append(ids,j),np.append(w,3.),np.append(days,0.),np.append(pct,100.),np.append(skip,False)
            if i<=0:continue
            ids,w,*_=s.history(uid)
            h=s.cat[ids[w>0]]
            for level in SENS:
                d=drift(h,len(s.names),level)
                if d["changed"] and d["lead"]==k and first[level] is None:first[level]=i
            if i not in (1,3,5,10,20,50):continue
            d=drift(h,len(s.names))
            extra=s.r.emb@s.r.emb[ids[-5:]].mean(0)
            pack=s.candidates(uid,pool,blocked=ids,extra=extra)
            idx=pack[0]
            scores=m.score(s.features(uid,pack))
            selected,_=s.adjusted(idx,scores,"adaptive",h)
            goal=a if target=="return" else b
            rows.append(dict(scenario=source+" / "+target,step=i,js=d["js"],alert=d["changed"],
                top10_share=np.mean(s.cat[idx[selected]]==goal),**first,**(dict(titles=s.v.title.iloc[idx[selected]].tolist()) if include_titles else {})))
        s.hist[uid]=orig
    return pd.DataFrame(rows)


def run():
    for name,fn in [("database",database),("bandits",bandits),("drift",timeline)]:
        df=fn()
        df.to_csv(OUT/f"phase_6_{name}.csv",index=False)
        print(name,df.tail(2),flush=True)


if __name__=="__main__":
    with threadpool_limits(1):run()

