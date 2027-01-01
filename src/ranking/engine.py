"""Two-stage retrieval, pre-cutoff feature snapshots and learned scoring."""
import json
from src.behaviour.observations import history_arrays, rates
import numpy as np
import pandas as pd
import lightgbm as lgb
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from src.behaviour.ranker import Ranker,PREVIOUS,Settings
from src.preprocessing.data import ROOT
from src.recommendation.hybrid import reciprocal

OUT=ROOT/"reports"
CFG=ROOT/"config/ranking_config.json"
POOLS=(50,100,200,500)
MODELS=("rrf","optimized","semantic","behaviour","logistic","learned","adaptive","balanced","discovery","trending","session")
SENS={"sensitive":(.08,3),"standard":(.16,4),"conservative":(.25,5)}
LABELS=dict(positive=3,observed=2,unknown=1,ignored=1,negative=0)


def js(p,q):
    m=(p+q)/2
    def kl(x):
        keep=x>0
        return (x[keep]*np.log2(x[keep]/m[keep])).sum()
    return float((kl(p)+kl(q))/2)


def drift(history,total=10,sensitivity="standard"):
    threshold,minimum=SENS[sensitivity]
    history=np.asarray(history,int)
    def dist(a,decay):
        w=2.**(-np.arange(len(a))[::-1]/decay)
        p=np.bincount(a,weights=w,minlength=total)+.02
        return p/p.sum()
    recent=dist(history[-6:],3)
    old=dist(history[:-6] if len(history)>6 else history,45)
    score=js(recent,old)
    lead=int(recent.argmax())
    run=int((history[-6:]==lead).sum())
    confidence=score*min(1,run/5)
    changed=bool(len(history)>=9 and run>=minimum and score>=threshold and recent[lead]-old[lead]>.25)
    return dict(js=score,confidence=confidence,changed=changed,lead=lead,recent=recent,old=old)


def label(row,config=LABELS):
    if row is None:return config["unknown"]
    if row.get("disliked") or row.get("skipped"):return config["negative"]
    if row.get("liked") or row.get("shared") or row.get("watch_percentage",0)>=75:return config["positive"]
    if row.get("impression") and not row.get("click"):return config["ignored"]
    return config["observed"]


def sample(ids,outcomes,rng,limit=40,labels=LABELS):
    observed=[i for i,j in enumerate(ids) if j in outcomes]
    unobserved=[i for i,j in enumerate(ids) if j not in outcomes]
    idx=np.r_[observed,rng.choice(unobserved,min(limit,len(unobserved)),replace=False)].astype(int)
    return idx,np.array([label(outcomes.get(ids[j]),labels) for j in idx],int)


def rerank(s,cat,creator,topic,x,mode,budget=2,seed=603):
    order=np.argsort(-s,kind="stable")
    if mode not in ("balanced","discovery","mmr","category","semantic_mmr","creator","repeat","explore"):
        return order[:10],s[order[:10]]
    n=len(s)
    active=np.zeros(n,bool)
    active[order[:10]]=True
    active|=s>=s.max()-(s.max()-s.min())*.45
    div=.12 if mode=="balanced" else .26
    selected,final=[],[]
    counts=np.zeros(n)
    owners=counts.copy()
    repeats=counts.copy()
    sim=counts.copy()
    random=np.random.default_rng(seed).random(n)
    all_terms=mode in ("balanced","discovery","mmr")
    for step in range(min(n,10)):
        penalty=np.zeros(n)
        if all_terms or mode=="category":penalty+=.45*counts
        if all_terms or mode=="creator":penalty+=owners
        if all_terms or mode=="repeat":penalty+=.55*repeats
        if all_terms or mode=="semantic_mmr":penalty+=sim
        adj=s-div*penalty
        if mode in ("discovery","explore") and step>=10-budget:adj=adj+.5*random
        adj[~active]=-np.inf
        adj[selected]=-np.inf
        j=adj.argmax()
        selected.append(j)
        final.append(adj[j])
        counts+=cat==cat[j]
        owners+=creator==creator[j]
        repeats+=topic==topic[j]
        sim=np.maximum(sim,x@x[j])
    return np.array(selected),np.array(final)


class Snapshot:
    def __init__(self,v,e,cut):
        self.cut=pd.Timestamp(cut)
        v=v[v.upload_date<self.cut].reset_index(drop=True)
        e=e[(e.timestamp<self.cut)&e.video_id.isin(v.video_id)].sort_values("timestamp")
        self.r=r=Ranker(v,e,self.cut)
        self.v=v
        self.ids=r.ids
        self.cat,self.names=pd.factorize(v.category,sort=True)
        self.creator=pd.factorize(v.creator_id,sort=True)[0]
        self.topic=pd.factorize(r.topics,sort=True)[0]
        self.duration=v.duration_seconds.to_numpy()
        self.age=(self.cut-v.upload_date).dt.days.to_numpy()
        self.novelty=-np.log2((1+r.h.counts)/(len(e)+len(v)))
        self.eng=e.groupby("video_id").weight.mean().reindex(self.ids,fill_value=0).to_numpy()
        self.hist={}
        for uid,g in e.groupby("user_id"):
            self.hist[uid]=history_arrays(self.ids.get_indexer(g.video_id),
                            (self.cut-g.timestamp).dt.total_seconds().to_numpy()/86400,
                            g.watch_percentage,g.liked,g.shared,g.skipped,g.disliked)

    def history(self,u):
        return self.hist.get(u,(np.array([],int),*[np.array([])]*4))

    def candidates(self,u,pool=500,blocked=(),hidden=(),extra=()):
        if pool not in POOLS: raise ValueError("Unsupported candidate count")
        if u not in self.hist and u!="NEW": raise ValueError("Unknown user")
        h=self.r.h
        pack=self.r.f.candidates(u,500)
        ix,ranks,values,n=pack
        allowed=~np.isin(ix,list(blocked))&~np.isin(self.r.creator[ix],list(hidden))
        ix,ranks,values=ix[allowed],ranks[allowed],values[allowed]
        if not len(ix):raise ValueError('No eligible candidates')
        pack=ix,ranks,values,n
        old=(ix,ranks[:,1:],values[:,1:],n)
        rr=Settings(**PREVIOUS["rrf"])
        scores=reciprocal(np.where(ranks[:,1:]<=rr.pool,ranks[:,1:],0))@np.array(rr.w)
        base={k:h.fuse(old,Settings(**PREVIOUS[k])) for k in ("rrf","optimized")}
        base["semantic"]=self.r.f.rank(pack,self.r.six)
        sources=[ix[np.argsort(-scores,kind="stable")]]
        for col in ranks.T:
            order=np.argsort(col,kind="stable")
            sources.append(ix[order[col[order]>0]])
        if len(extra):
            sources.insert(0,ix[np.argsort(-extra[ix],kind="stable")])
        from itertools import zip_longest
        merged=dict.fromkeys(j for group in zip_longest(*sources) for j in group if j is not None)
        ids=np.array(list(merged)[:pool],int)
        pos=np.searchsorted(ix,ids)
        return ids,values[pos],scores[pos],base

    def features(self,u,pack):
        idx,raw,rr,_=pack
        ids,w,days,pct,skip=self.history(u)
        cats=self.cat[ids]
        n=len(ids)
        def profile(groups,weights,values):
            mass=np.bincount(groups,weights=weights,minlength=int(values.max())+1)
            return mass[values]/max(1,np.abs(mass).sum())
        cat=self.cat[idx]
        recent=w*2.**(-days/14)
        long=profile(cats,w,cat)
        short=profile(cats[-10:],recent[-10:],cat)
        session=profile(cats[-3:],w[-3:],cat)
        change=drift(cats[w>0],len(self.names))
        pos=ids[w>0][-5:]
        sim=self.r.emb[idx]@self.r.emb[pos].T if len(pos) else np.zeros((len(idx),1))
        completion,skip_rate=rates(pct,skip)
        feat=dict(category=cat,creator=self.creator[idx],duration=self.duration[idx],age=self.age[idx],
                  popularity=self.r.h.counts[idx],engagement=self.eng[idx],novelty=self.novelty[idx],
                  historical_affinity=long,recent_affinity=short,session_affinity=session,
                  creator_affinity=profile(self.creator[ids],w,self.creator[idx]),
                  topic_affinity=profile(self.topic[ids],w,self.topic[idx]),
                  repetition=np.sum(self.topic[idx,None]==self.topic[ids[-8:]],axis=1),
                  recent_similarity=sim.max(1),mean_similarity=sim.mean(1),change=short-long,
                  frequency=np.sum(days<=30),completion=completion,
                  skip_rate=skip_rate,interest_diversity=len(set(cats[w>0])),
                  activity=n,recency=days[-1] if n else 999,js=change["js"],rrf=rr)
        feat.update(zip(["semantic","tfidf","item_knn","user_knn","als","pop_signal"],raw.T))
        return pd.DataFrame(feat,dtype=np.float32)

    def adjusted(self,idx,scores,mode,history,sensitivity="standard"):
        d=drift(history,len(self.names),sensitivity)
        cats=self.cat[idx]
        gain=min(3.,.18+4*d["confidence"]) if d["changed"] else .12
        if mode=="session":gain=2.5
        s=scores.copy()
        if mode not in ("learned","trending"):s=s+gain*(d["recent"][cats]-d["old"][cats])
        if mode=="trending":s=.65*s+1.4*self.r.h.cb.pop[idx]+.4*self.r.h.newness[idx]
        budget=1+int(d["recent"].max()<.7)
        return rerank(s,cats,self.creator[idx],self.topic[idx],self.r.emb[idx],mode,budget)


class Model:
    def fit(self,x,y,groups,trees=55,grades=LABELS):
        if sum(groups)!=len(y) or len(x)!=len(y) or min(groups)<2:raise ValueError("Bad query groups")
        self.columns=list(x.columns)
        self.scaler=StandardScaler()
        self.lr=LogisticRegression(max_iter=350,random_state=603)
        self.lr.fit(self.scaler.fit_transform(x),y==grades['positive'],sample_weight=np.where(y==grades['unknown'],.2,1))
        data=lgb.Dataset(x,label=y,group=groups,categorical_feature=["category","creator"])
        self.tree=lgb.train(dict(objective="lambdarank",metric="ndcg",verbosity=-1,
              learning_rate=.06,num_leaves=12,min_data_in_leaf=60,seed=603,num_threads=2,
              deterministic=True,force_col_wise=True,device_type="cpu"),data,num_boost_round=trees)
        return self

    def score(self,x,logistic=False):
        if logistic:return self.lr.decision_function(self.scaler.transform(x))
        return self.tree.predict(x.to_numpy(),num_threads=1)

    def explain(self,x,j):
        c=self.tree.predict(x.iloc[[j]].to_numpy(),pred_contrib=True,num_threads=1)[0]
        return dict(zip(self.columns+["intercept"],c.tolist()))

    def save(self,path):
        self.tree.save_model(str(path.with_suffix(".txt")))
        np.savez(path.with_suffix(".npz"),mean=self.scaler.mean_,scale=self.scaler.scale_,
                 coef=self.lr.coef_,bias=self.lr.intercept_)

    @classmethod
    def load(cls,path):
        m=cls()
        m.tree=lgb.Booster(model_file=str(path.with_suffix(".txt")))
        m.columns=m.tree.feature_name()
        m.lr=LogisticRegression()
        m.scaler=StandardScaler()
        with np.load(path.with_suffix(".npz"),allow_pickle=False) as f:
            m.scaler.mean_,m.scaler.scale_=f["mean"],f["scale"]
            m.lr.coef_,m.lr.intercept_,m.lr.classes_=f["coef"],f["bias"],np.array([False,True])
        m.scaler.feature_names_in_=np.array(m.columns,dtype=object)
        m.scaler.n_features_in_=len(m.columns)
        return m
