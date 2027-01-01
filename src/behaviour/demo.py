"""Scripted preference switch, always isolated from development histories."""
import json,time
import numpy as np
import pandas as pd
from src.behaviour.store import Store,LOCAL,token
from src.preprocessing.data import ROOT

OUT=ROOT/"reports"


def experiment(r):
    path=LOCAL/"experiments"/(token()+".sqlite")
    db=Store(r.h.v,path,r.policy)
    start=int(time.time())-10*86400
    uid=db.create(["Gaming"],experiment="gaming-tech")
    gaming=list(r.h.ids[r.bycat["Gaming"][:500:51]])
    tech=list(r.h.ids[r.bycat["Technology"][:500:51]])
    timings=[]
    timeline=[]
    snapshots={}
    def send(kind,vid,ts,seconds=0):
        t=time.perf_counter()
        db.record(uid,sid,kind,vid,ts=ts,seconds=seconds,source="simulation")
        timings.append(dict(kind=kind,ms=1000*(time.perf_counter()-t)))
    sid=db.start(uid,start)
    for i,vid in enumerate(gaming[:5]):
        send("completion",vid,start+2000*(i+1),db.catalog[vid][2])
        send("like",vid,start+2000*(i+1)+1)
    db.record(uid,sid,"session_end",ts=start+11000)
    base=start+9*86400
    sid=db.start(uid,base)
    def snapshot(step,ts):
        state=db.state(uid,sid,ts)
        outputs={}
        for balanced in (False,True):
            name="balanced" if balanced else "relevance"
            rows=r.feed(db,uid,sid,balanced,ts)
            outputs[name]=rows
            timeline.append(dict(step=step,mode=name,gaming=state["dynamic"].get("Gaming",0),
                                 technology=state["dynamic"].get("Technology",0),
                                 gaming_picks=sum(a["category"]=="Gaming" for a in rows),
                                 technology_picks=sum(a["category"]=="Technology" for a in rows),
                                 shift=" ".join(state["shift"]),top=rows[0]["video_id"]))
        snapshots[step]=outputs
    snapshot(0,base)
    for i in range(5):
        ts=base+2000*(i+1)
        send("completion",tech[i],ts,db.catalog[tech[i]][2])
        send("like",tech[i],ts+1)
        snapshot(2*i+1,ts+1)
        send("skip",gaming[i+5],ts+10,3)
        snapshot(2*i+2,ts+10)
    final=db.state(uid,sid,ts+11)
    db.record(uid,sid,"session_end",ts=ts+12)
    table=pd.DataFrame(timeline)
    table.to_csv(OUT/"phase_5_timeline.csv",index=False)
    times=pd.DataFrame(timings)
    times.to_csv(OUT/"phase_5_latency.csv",index=False)
    watches=pd.DataFrame(final["watches"])
    watches["sid"]=pd.factorize(watches.sid)[0]+1
    watches.to_csv(OUT/"phase_5_watches.csv",index=False)
    data={k:snapshots[n] for k,n in [("before",0),("after",10)]}
    (OUT/"phase_5_feeds.json").write_text(json.dumps(data,indent=2))
    db.engine.dispose()
    speed={}
    for name,g in table.groupby("mode"):
        win=g[g.technology_picks>g.gaming_picks]
        speed[name]=int(win.step.min()) if len(win) else None
    result=dict(experiment=path.stem,observed_events=len(times),storage_bytes=path.stat().st_size,
                mean_ms=times.ms.mean(),p95_ms=times.ms.quantile(.95),first_tech_majority=speed,
                shift=final["shift"],**data)
    print("Demo",path.stem,speed,final["shift"])
    return result
