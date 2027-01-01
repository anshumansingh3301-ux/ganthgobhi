"""Six-source ranking and evidence-constrained semantic MMR."""
from dataclasses import dataclass
import numpy as np
import pandas as pd
from src.recommendation.hybrid import KEYS,scale,reciprocal

SIGNALS=("semantic",)+KEYS
INITIAL=(.25,.20,.25,.15,.10,.05)


@dataclass(frozen=True)
class Six:
    weights:tuple=INITIAL
    strategy:str="weighted"
    pool:int=100
    penalty:float=0
    cap:int=10
    explore:float=0
    floor:float=.25
    seed:int=7445

    def __post_init__(self):
        w=np.asarray(self.weights)
        if w.shape!=(6,) or not np.isfinite(w).all() or w.min()<0 or w.sum()<=0:
            raise ValueError("Six non-negative weights required")
        if self.strategy not in ("weighted","adaptive","rrf") or self.pool<10 or self.cap<1:
            raise ValueError("Invalid fusion configuration")
        if any(not 0<=s<=1 for s in [self.explore,self.penalty,self.floor]):
            raise ValueError("Controls must lie in [0,1]")


class NeuralFusion:
    def __init__(self,h,semantic):
        self.h=h
        self.sem=semantic
        if not h.ids.equals(semantic.ids):
            raise ValueError("Mismatched catalogue order")
        self.topics=h.v.tags.str.split(",").str[1].to_numpy()

    def candidates(self,uid,pool=100):
        idx,r,raw,n=self.h.candidates(uid,pool)
        semantic=self.sem.scores(uid) if self.sem.profile(uid) else np.zeros(len(self.h.ids))
        semantic[self.sem.history.get(uid,([],))[0]]=0
        eligible=np.flatnonzero(semantic>0)
        top=eligible[np.argsort(-semantic[eligible],kind="stable")[:pool]]
        ids=np.union1d(idx,top)
        ranks=np.zeros((len(ids),6),dtype=int)
        ranks[np.searchsorted(ids,idx),1:]=r
        ranks[np.searchsorted(ids,top),0]=np.arange(1,len(top)+1)
        values=np.zeros_like(ranks,dtype=float)
        values[np.searchsorted(ids,idx),1:]=raw
        values[:,0]=semantic[ids]
        return ids,ranks,values,n

    def rank(self,pack,cfg,detail=False):
        ids,r,raw,n=pack
        w=np.array(cfg.weights,dtype=float)
        if cfg.strategy=="adaptive":
            w*=([2,2,.2,.2,.1,3] if n<8 else [1.4,1.6,.7,.7,.5,1.5] if n<30
                else [1,1,1,1,1,1] if n<45 else [.9,.8,1.3,1.2,1.4,.6])
        r=np.where(r<=cfg.pool,r,0)
        w*=(r>0).any(axis=0)
        if not w.any():
            w[-1]=1
        w/=w.sum()
        keep=(r[:,w>0]>0).any(axis=1)
        ids,r,raw=ids[keep],r[keep],raw[keep]
        z=reciprocal(r) if cfg.strategy=="rrf" else np.column_stack(
            [scale(np.where(r[:,j]>0,raw[:,j],np.nan)) for j in range(6)])
        parts=z*w
        base=parts.sum(axis=1)
        order=np.argsort(-base,kind="stable")
        selected=order[:10]
        scores=base[selected]
        if (cfg.penalty or cfg.explore or cfg.cap<10) and len(order):
            # Backfill from original top ten if the relative relevance gate is too strict.
            pool=order[:max(10,int((base>=cfg.floor*base.max()).sum()))]
            ix=ids[pool]
            cat,creator,topic=self.h.categories[ix],self.h.creators[ix],self.topics[ix]
            x=self.sem.x[ix]
            chosen,final=[],[]
            bonus=cfg.explore*(.6*self.h.newness[ix]+.25/(1+self.h.counts[ix])+
                               .15*np.random.default_rng(cfg.seed).random(len(ix)))
            counts=np.zeros(len(ix))
            repeats=counts.copy()
            duplicate=counts.copy()
            for _ in range(min(10,len(ix))):
                adjusted=base[pool]+bonus-cfg.penalty*(duplicate+.12*counts+.12*repeats)
                adjusted[chosen]=-np.inf
                allowed=(counts<cfg.cap)&np.isfinite(adjusted)
                if allowed.any():
                    adjusted[~allowed]=-np.inf
                j=adjusted.argmax()
                chosen.append(j)
                final.append(adjusted[j])
                counts+=cat==cat[j]
                repeats+=topic==topic[j]
                duplicate=np.maximum(duplicate,.55*(x@x[j])+.25*(cat==cat[j])+.2*(creator==creator[j]))
            selected=pool[chosen]
            scores=final
        if not detail:
            return ids[selected]
        return [dict(video_id=self.h.ids[ids[j]],title=self.h.v.title.iat[ids[j]],category=self.h.categories[ids[j]],
                     score=float(scores[t]),base=float(base[j]),adjustment=float(scores[t]-base[j]),
                     contributions=dict(zip(SIGNALS,parts[j].tolist())),weights=dict(zip(SIGNALS,w.tolist())),
                     collaborative=float(parts[j,2:5].sum())) for t,j in enumerate(selected)]

    def recommend(self,uid,cfg):
        return self.rank(self.candidates(uid,cfg.pool),cfg,True)

    def explain(self,uid,vid,cfg):
        for row in self.recommend(uid,cfg):
            if row["video_id"]==vid:
                row["semantic_evidence"]=self.sem.explain_semantic_recommendation(uid,vid)
                row["strongest"]=max(row["contributions"],key=row["contributions"].get)
                return row
        return {"reason":"Outside current top ten."}
