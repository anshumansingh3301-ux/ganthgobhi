"""Deterministic reduction of UTC-ordered GanthGobhi events."""
from collections import defaultdict,Counter
from dataclasses import dataclass,field


DAY=86400
DEFAULT=dict(like=3,share=4,save=3,completion=3,replay=2,follow=4,skip=-1,dislike=-5,
             not_interested=-6,watch=2,click=.15)
TYPES=set("impression click play pause resume seek completion progress replay skip like unlike dislike share save search follow unfollow not_interested hide unhide session_start session_end".split())
WATCH=set("play pause resume seek completion progress replay skip".split())


@dataclass(frozen=True)
class Policy:
    mix:tuple=(.3,.3,.4)
    windows:tuple=(1,7,365)
    half:tuple=(.25,3,90)
    weights:dict=field(default_factory=lambda:DEFAULT.copy())
    creator_limit:int=2
    category_limit:int=5
    explore:int=2

    def __post_init__(self):
        import math
        if (len(self.mix)!=3 or len(self.half)!=3 or len(self.windows)!=3 or min(self.mix)<0
                or sum(self.mix)<=0 or min((*self.windows,*self.half))<=0
                or not all(math.isfinite(v) for v in (*self.mix,*self.windows,*self.half,*self.weights.values()))
                or self.creator_limit<1 or self.category_limit<1 or not 0<=self.explore<=10):
            raise ValueError("Invalid policy")


def normalize(values):
    total=sum(map(abs,values.values()))
    return {k:v/total for k,v in values.items() if v} if total else {}


class Accumulator:
    """Keep sufficient statistics per session and video."""
    def __init__(self,catalog,prefs=()):
        self.catalog=catalog
        self.prefs=prefs
        self.signals={}
        self.states={}
        self.creators=defaultdict(dict)
        self.votes={}
        self.counts=Counter()
        self.exposures=Counter()
        self.clicks=self.searches=0
        self.times={}
        self.seen=set()
        self.blocked=set()
        self.latest=None
        self.last=-1

    def add(self,r):
        catalog,signals,states,creators,votes=self.catalog,self.signals,self.states,self.creators,self.votes
        counts,exposures,times,seen,blocked=self.counts,self.exposures,self.times,self.seen,self.blocked
        self.last=r["ts"]
        if r["kind"]=="session_start": self.latest=r["sid"]
        def put(key,kind,row,value=1):
            signals.setdefault((key,kind),(row,value))
        kind,vid,sid=r["kind"],r.get("vid"),r["sid"]
        if sid=="retained":
            creators[catalog[vid][1]]["hidden"]=True
            return
        counts[kind]+=1
        times.setdefault(sid,[r["ts"],r["ts"]])[1]=r["ts"]
        if kind=="search":
            self.searches+=1
        if not vid:
            return
        category,creator,duration=catalog[vid]
        k=(sid,vid)
        if kind=="impression":
            exposures[k]+=1
        if kind=="click":
            if exposures[k]:
                exposures[k]-=1
                self.clicks+=1
            put(vid,kind,r)
        if kind in ("follow","unfollow","hide","unhide"):
            flag="hidden" if kind in ("hide","unhide") else "followed"
            creators[creator][flag]=kind in ("hide","follow")
            if kind=="follow":
                put(creator,kind,r)
            if kind=="unfollow":
                signals.pop((creator,"follow"),None)
        if kind in ("like","unlike","dislike"):
            if votes.get(vid)!=kind:
                for x in ("like","dislike"):
                    signals.pop((vid,x),None)
                votes[vid]=kind
                if kind!="unlike":
                    put(vid,kind,r)
        if kind in ("not_interested","share","save"):
            put(vid,kind,r)
            if kind=="not_interested":
                blocked.add(vid)
        if kind in WATCH:
            st=states.setdefault(k,dict(seconds=0,paused=False,completed=False,skipped=False,replayed=False))
            if kind=="replay":
                st["replayed"]=True
                st["paused"]=False
                put(vid,kind,r)
            if kind in ("resume","play"):
                st["paused"]=False
            # Simulator counters represent cumulative content at 1x. Real player
            # wall time and unique timeline spans are reduced by behaviour.coverage.
            # Never pass private elapsed seconds into the simulator.
            if kind in ("progress","pause","completion","skip") and not st["paused"]:
                if r.get("seconds",0)>st["seconds"]:
                    st["stamp"]=r["ts"]
                    st["seconds"]=min(duration,r["seconds"])
            if kind=="pause":
                st["paused"]=True
            if kind=="completion" and not st["paused"] and st["seconds"]>=.9*duration:
                st["completed"]=True
                put(vid,kind,r)
            fraction=st["seconds"]/duration
            if kind=="skip":
                if not st["skipped"]:
                    st["stamp"]=r["ts"]
                st["skipped"]=True
                put(vid,kind,r,1 if fraction<.2 else .2)
            if fraction>signals.get((vid,"watch"),(None,0))[1]:
                signals[vid,"watch"]=(r,fraction)
            if kind in ("play","skip","replay","completion") or fraction>0:
                seen.add(vid)

    def value(self,now,session,policy):
        return render(self,now,session,policy)


def reduce_events(events,catalog,now,session,prefs=(),policy=None):
    acc=Accumulator(catalog,prefs)
    for r in sorted((a for a in events if a["ts"]<=now),key=lambda a:(a["ts"],a.get("seq",0))):
        acc.add(r)
    return acc.value(now,session,policy or Policy())


def render(acc,now,session,policy):
    catalog,signals,states,creators,votes=acc.catalog,acc.signals,acc.states,acc.creators,acc.votes
    counts,times,seen,blocked=acc.counts,acc.times,acc.seen,acc.blocked.copy()
    clicks,prefs=acc.clicks,acc.prefs
    categories=defaultdict(set)
    blocked.update(v for v,x in votes.items() if x=="dislike")
    buckets=[Counter() for _ in range(3)]
    video=[Counter() for _ in range(3)]
    creator_scores=Counter()
    for (_,name),(r,amount) in signals.items():
        vid=r["vid"]
        cat,creator,_=catalog[vid]
        age=(now-r["ts"])/DAY
        weight=policy.weights.get(name,DEFAULT[name])*amount
        if r["sid"]==session and weight>=1 and age<=policy.windows[0]:
            categories[cat].add(vid)
        for i in range(3):
            if age>policy.windows[i] or (i==0 and r["sid"]!=session):
                continue
            score=weight*2**(-age/policy.half[i])
            buckets[i][cat]+=score
            video[i][vid]+=score
            if i==2:
                creator_scores[creator]+=score
    for cat in prefs:
        buckets[2][cat]+=4
    def combine(parts):
        result=Counter()
        for p,m in zip(parts,policy.mix):
            # An isolated click should not occupy a full memory bucket.
            if p and sum(abs(v) for v in p.values())<=.15 and counts["click"]:
                m*=.05
            for key,val in normalize(p).items():
                result[key]+=m*val
        return normalize(result)
    combined=combine(buckets)
    current,short,long=map(normalize,buckets)
    # A single weak click cannot establish an interest.
    strength=min(1,sum(abs(v) for v in buckets[2].values())/3)
    if not any(a not in ("click","session_start","session_end","impression","search") for a in counts):
        strength=min(strength,.05) if not prefs else strength
    shift=[c for c,ids in categories.items() if len(ids)>=2 and current.get(c,0)>.25
           and current.get(c,0)-long.get(c,0)>.15]
    watches=[(k,x) for k,x in states.items() if x["seconds"] or x["skipped"] or x["replayed"]]
    n=max(len(watches),1)
    seconds=sum(x["seconds"] for _,x in watches)
    hours=sum(b-a for a,b in times.values())/3600
    analytics=dict(watch_percentage=100*sum(x["seconds"]/catalog[k[1]][2] for k,x in watches)/n,
        average_watch_duration=seconds/n,watch_seconds=seconds,views=len(watches),
        completion_rate=sum(x["completed"] for _,x in watches)/n,
        skip_rate=sum(x["skipped"] for _,x in watches)/n,replay_rate=sum(x["replayed"] for _,x in watches)/n,
        impressions=counts["impression"],clicks=counts["click"],ctr=clicks/max(1,counts["impression"]),
        like_rate=sum(votes.get(k[1])=="like" for k,_ in watches)/n,
        share_rate=sum((k[1],"share") in signals for k,_ in watches)/n,
        search_frequency=acc.searches/max(1,len(times)),session_seconds={s:b-a for s,(a,b) in times.items()},
        recency_seconds=now-max(b for a,b in times.values()) if times else None,
        engagements_per_session=sum(k in ("like","share","save","completion","dislike") for _,k in signals)/max(1,len(times)),
        observed_hours=hours,event_counts=dict(counts))
    return dict(session=current,short=short,long=long,dynamic=combined,strength=strength,shift=shift,
                video=combine(video),creator=normalize(creator_scores),creators={k:v.copy() for k,v in creators.items()},
                seen=sorted(seen),blocked=sorted(blocked),votes=votes.copy(),analytics=analytics,
                watches=[dict(sid=k[0],vid=k[1],**st) for k,st in watches])
