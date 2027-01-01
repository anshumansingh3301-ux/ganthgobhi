"""Exact dense-vector retrieval and signed multi-interest profiles."""
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from src.recommendation.embeddings import Encoder


def unit(x):
    return x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1e-9)


class Semantic:
    def __init__(self,v,e,x,key,asof,multi=False):
        self.v=v.reset_index(drop=True)
        self.ids=pd.Index(v.video_id)
        self.key=key
        self.encoder=None
        self.x=x
        self.multi=multi
        self.cats=v.category.to_numpy()
        self.counts=e.video_id.value_counts().reindex(self.ids,fill_value=0).to_numpy()
        self.pop=e.weight.clip(lower=0).groupby(e.video_id).sum().reindex(self.ids,fill_value=0).to_numpy()
        self.pop=self.pop/max(1,self.pop.max())
        if (e.timestamp>=asof).any() or (v.upload_date>=asof).any() or not e.video_id.isin(self.ids).all():
            raise ValueError("Out-of-window data")
        self.history={}
        for uid,g in e.groupby("user_id"):
            ids=self.ids.get_indexer(g.video_id)
            days=(asof-g.timestamp).dt.total_seconds().to_numpy()/86400
            w=g.weight.to_numpy()*np.exp2(-days/120)
            self.history[uid]=(ids,w)
        self.profiles={}

    def vid(self,vid):
        if vid not in self.ids:
            raise ValueError("Unknown video")
        return self.ids.get_loc(vid)

    def get_video_embedding(self,video_id):
        return self.x[self.vid(video_id)].copy()

    def table(self,scores,n,exclude=()):
        if type(n)!=int or n<1:
            raise ValueError("Expected positive top_n")
        valid=np.ones(len(scores),bool)
        valid[list(exclude)]=False
        ids=np.flatnonzero(valid)
        idx=ids[np.argsort(-scores[ids],kind="stable")[:n]]
        return self.v.iloc[idx][["video_id","title","category"]].assign(score=scores[idx]).reset_index(drop=True)

    def semantic_search(self,query,top_n=10):
        if not query.strip():
            raise ValueError("Empty search")
        self.encoder=self.encoder or Encoder(self.key)
        return self.table(self.x@self.encoder.encode([query])[0],top_n)

    def get_semantically_similar_videos(self,video_id,top_n=10):
        j=self.vid(video_id)
        return self.table(self.x@self.x[j],top_n,[j])

    def profile(self,uid):
        if uid=="NEW":
            return None
        if uid not in self.history:
            raise ValueError("Unknown user. Try U0001 or NEW.")
        if uid in self.profiles:
            return self.profiles[uid]
        ids,w=self.history[uid]
        if not (w>0).any():
            return None
        vec=self.x[ids]
        negative=np.maximum(-w,0)@vec
        penalty=.25*unit(negative)
        average=unit(np.maximum(w,0)@vec)
        cats=self.cats[ids]
        groups=[]
        for cat in np.unique(cats[w>0]):
            mask=(cats==cat)&(w>0)
            groups.append((w[mask].sum(),cat,unit(w[mask]@vec[mask])))
        groups.sort(reverse=True,key=lambda g:g[0])
        groups=groups[:3]
        mass=np.sqrt([g[0] for g in groups])
        centers=np.stack([g[2] for g in groups])
        mean=unit(mass@centers) if self.multi else average
        result=(unit(mean-penalty).astype("f"),unit(centers-penalty).astype("f"),[g[1] for g in groups])
        self.profiles[uid]=result
        return result

    def build_user_embedding(self,user_id):
        p=self.profile(user_id)
        return p[0].copy() if p else np.zeros(self.x.shape[1],dtype="f")

    def scores(self,uid):
        p=self.profile(uid)
        if not p:
            return self.pop.copy()
        s=self.x@p[0]
        return .7*s+.3*(self.x@p[1].T).max(axis=1) if self.multi else s

    def get_semantic_recommendations(self,user_id,top_n=10):
        return self.table(self.scores(user_id),top_n,self.history.get(user_id,([],))[0])

    def explain_semantic_recommendation(self,user_id,video_id):
        j=self.vid(video_id)
        p=self.profile(user_id)
        if j in self.history.get(user_id,([],))[0]:
            return dict(reason="Previously seen")
        if not p:
            return dict(reason="Popularity fallback",similarity=None)
        ids,w=self.history[user_id]
        pos=ids[w>0]
        sim=self.x[pos]@self.x[j]
        matches=[dict(id=self.ids[pos[t]],title=self.v.title.iat[pos[t]],cosine=float(sim[t]))
                 for t in np.argsort(-sim)[:3]]
        return dict(similarity=float(self.scores(user_id)[j]),interests=p[2],matches=matches,
                    reason="Closest positive history by text cosine. Profile also discounts skips, dislikes and old events.")


class Keyword:
    def __init__(self,v):
        self.vec=TfidfVectorizer(stop_words="english",sublinear_tf=True)
        self.x=self.vec.fit_transform(v.text)

    def scores(self,q):
        return (self.x@self.vec.transform([q]).T).toarray().ravel()
