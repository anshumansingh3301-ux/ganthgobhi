"""Interactive Phase 6 commands. Local queries stay in process."""
import time,json
import numpy as np
from threadpoolctl import threadpool_limits
from src.evaluation.controls6 import read
from src.evaluation.phase6 import Snapshot,inputs,START,Model,MODEL,CFG,compare
from src.evaluation.lab6 import timeline,bandits,database
from src.ranking.engine import drift,SENS
from src.behaviour.store import Store


def local(s,db,uid):
    now=time.time()
    state=db.state(uid,now=now)
    with db.engine.connect() as con:
        _,events=db._read(con,uid)
    records=[]
    for event in events:
        v=event.get("vid")
        kind=event["kind"]
        if not v or event["ts"]>now or kind not in ("like","completion","share","save","dislike","skip","not_interested"):continue
        records.append((s.ids.get_loc(v),db.policy.weights.get(kind,0.),(now-event["ts"])/86400,
                       100*event["seconds"]/event["duration"],kind=="skip"))
    if records:s.hist["NEW"]=tuple(map(np.array,zip(*records)))
    hidden=[c for c,flags in state["creators"].items() if flags.get("hidden")]
    blocked=state["seen"]+state["blocked"]+[v for v,k in state["votes"].items() if k=="dislike"]
    extra=s.r.score(state,s.r.signals(state))
    return dict(blocked=s.ids.get_indexer(blocked),hidden=hidden,extra=extra),state


@threadpool_limits.wrap(limits=1)
def handle(choice,show):
    if choice=="49":return show(read("importance"))
    if choice=="51":return show(timeline())
    if choice=="53":return show(bandits().groupby("policy").mean().reset_index())
    if choice=="55":
        df=read("user_metrics")
        print("Controls",*df.model.unique())
        control=input("Control [rrf]: ") or "rrf"
        if control not in set(df.model):raise ValueError("Unknown model")
        return show(compare(df,control,input("Offline ID [offline6]: ") or "offline6",int(input("Seed [603]: ") or 603)))
    if choice=="56":return show(database())
    if choice=="57":
        print("Frozen synthetic quarter, sampled training, no live exposure metrics")
        show(read("candidates"))
        show(read("cold"))
        return show(read("evaluation"))
    if choice=="54":show(read("evaluation"))
    uid=input("Synthetic ID [U0997] or local:<id>: ").strip() or "U0997"
    s=Snapshot(*inputs(),START)
    kwargs={}
    state=None
    if uid.startswith("local:"):
        db=Store(s.v)
        try:kwargs,state=local(s,db,uid[6:])
        finally:db.engine.dispose()
        uid="NEW"
    if uid not in s.hist and uid!="NEW":raise ValueError("Unknown user")
    ids,w,*_=s.history(uid)
    h=s.cat[ids[w>0]]
    if choice=="50":
        for k in SENS:
            d=drift(h,len(s.names),k)
            print(k,"JS",round(d["js"],4),"shift",d["changed"],"lead",s.names[d["lead"]] if len(h) else "unknown")
        return
    pool=json.loads(CFG.read_text())["pool"]
    pack=s.candidates(uid,pool,**kwargs)
    idx=pack[0]
    if not len(idx):raise ValueError("No eligible videos")
    x=s.features(uid,pack)
    m=Model.load(MODEL)
    pred=m.score(x)
    if state:
        # Actual local session preference supplements the sampled training proxy.
        boost=np.array([state["session"].get(c,0.) for c in s.r.cat[idx]])
    else:boost=np.zeros(len(idx))
    modes={"46":["learned","balanced","discovery","trending","session"],
           "47":["learned"],"48":["balanced"],"52":["balanced","discovery","semantic_mmr","creator","repeat","category","mmr"],
           "54":["learned","balanced","adaptive","logistic","discovery","explore"]}[choice]
    if choice in ("46","54","52"):
        selected=input(" / ".join(modes)+" or all [all]: ") or "all"
        if selected!="all":
            if selected not in modes:raise ValueError("Unknown mode")
            modes=[selected]
    for mode in modes:
        score=m.score(x,True) if mode=="logistic" else pred
        order,final=s.adjusted(idx,score+boost*(mode=="session"),"learned" if mode=="logistic" else mode,h)
        result=s.v.iloc[idx[order]][["video_id","title","category"]].copy()
        result["score"]=final
        print(mode,"ranking units, uncalibrated")
        show(result)
        if choice=="48":
            j=int(input("Rank [1]: ") or 1)-1
            if not 0<=j<len(order):raise ValueError("Invalid rank")
            row=order[j]
            print("Raw",pred[row],"rerank adjustment",final[j]-pred[row])
            for feature,value in sorted(m.explain(x,row).items(),key=lambda pair:-abs(pair[1])):
                if value:print(feature,round(value,7))
