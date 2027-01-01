"""Fold local signals into fixed catalogue representations without writing personal factors."""
import json
from collections import Counter
import numpy as np
from scipy.sparse import csr_matrix
from sklearn.preprocessing import normalize
from src.evaluation.phase4 import START,LOCK,PREVIOUS,build,Six
from src.recommendation.hybrid import Settings
from src.recommendation.semantic import unit
from src.recommendation.collaborative import solve_rows
from src.behaviour.features import Policy
from src.behaviour.store import LOCAL

PHASE5=LOCK.with_name("behaviour.json")


def selected():
    return Policy(**json.loads(PHASE5.read_text())) if PHASE5.exists() else Policy()


def positive(x):
    x=np.maximum(0,np.asarray(x).ravel())
    return x/max(1e-7,x.max())


class Ranker:
    def __init__(self,v,e,cut=START,policy=None,batch=None):
        self.policy=policy or selected()
        self.lock=json.loads(LOCK.read_text())
        if batch is not None:
            import joblib
            self.f=joblib.load(batch)
            if self.f.h.ids.tolist()!=v.video_id.tolist():
                raise ValueError("Mismatched catalogue")
        else:
            self.f=build(v,e,cut,self.lock)
        self.h=self.f.h
        self.ids=self.h.ids
        self.cat=self.h.categories
        self.creator=self.h.creators
        self.topics=self.f.topics
        self.emb=self.f.sem.x
        self.centroids={c:unit(self.emb[self.cat==c].mean(0)) for c in set(self.cat)}
        self.user_vectors=normalize(self.h.models["user"].x.maximum(0))
        self.bycat={c:np.flatnonzero(self.cat==c) for c in set(self.cat)}
        self.bycreator={c:np.flatnonzero(self.creator==c) for c in set(self.creator)}
        self.six=Six(**self.lock["configs"][self.lock["semantic_best"]])

    def packs(self,uid):
        return self.h.candidates(uid,100),self.f.candidates(uid,self.six.pool)

    def baseline(self,packs,mode,exclude):
        p=packs[mode=="semantic"]
        ok=~np.isin(p[0],exclude)
        q=(*[a[ok] for a in p[:3]],p[3])
        if mode=="semantic": return self.f.rank(q,self.six)
        return self.h.fuse(q,Settings(**PREVIOUS[mode]))

    def prior(self,packs):
        idx,r,raw,n=packs[0]
        scores=np.zeros(len(self.ids))
        if len(idx):
            rows=self.h.fuse(packs[0],Settings(**PREVIOUS["optimized"]),len(idx),True)
            for row in rows:
                scores[self.ids.get_loc(row["video_id"])]=row["base"]
        return positive(scores)

    def signals(self,state):
        vec=state["video"]
        d=len(self.ids)
        signals={"popular":self.h.cb.pop*.18}
        if vec:
            idx=self.ids.get_indexer(list(vec))
            values=np.array(list(vec.values()),dtype="f")
            q=csr_matrix((values,([0]*len(idx),idx)),shape=(1,d))
            x=self.h.cb.x
            signals["text"]=positive((x@normalize(q@x).T).toarray())*.14
            signals["semantic"]=positive(self.emb@unit(values@self.emb[idx]))*.18
            item=self.h.models["item"]
            signals["item"]=positive((q@item.graphs["item"]).toarray())*.11
            sims=(self.user_vectors@normalize(q.maximum(0)).T).toarray().ravel()
            top=np.argsort(-sims,kind="stable")[:50]
            signals["user"]=positive(sims[top]@item.x[top])*.10
            y=self.h.models["als"].item_factors
            signals["als"]=positive(y@solve_rows(q*10,y,1.,2.)[0])*.09
        return signals

    def score(self,state,signals,mode="dynamic",prior=None):
        interest=state[{"session":"session","decay":"short"}.get(mode,"dynamic")]
        strength=state["strength"]
        aff=np.zeros(len(self.ids))
        center=np.zeros(self.emb.shape[1],dtype="f")
        for cat,val in interest.items():
            aff[self.bycat[cat]]=np.tanh(2*val)
            center+=val*self.centroids[cat]
        context=.55*aff+.16*(self.emb@unit(center))
        for creator,val in state["creator"].items():
            context[self.bycreator[creator]]+=.12*val
        score=signals["popular"]+strength*(context+sum(a for k,a in signals.items() if k!="popular"))
        if prior is not None:
            score=.68*prior+.32*score
        for c,flags in state["creators"].items():
            if flags.get("hidden"): score[self.bycreator[c]]=-np.inf
        blocked=state["seen"]+state["blocked"]
        if blocked: score[self.ids.get_indexer(blocked)]=-np.inf
        return score

    def rank(self,scores,balanced=False):
        ids=np.argsort(-scores,kind="stable")
        ids=ids[np.isfinite(scores[ids])]
        if not balanced or len(ids)<2: return ids[:10]
        p=self.policy
        top=ids[:max(10,min(500,int(np.sum(scores[ids]>=.30*max(0,scores[ids[0]])))))]
        cats,creators,topics=self.cat[top],self.creator[top],self.topics[top]
        repeats=np.zeros(len(top))
        ct=repeats.copy()
        cr=repeats.copy()
        order=[]
        for i in range(min(10,len(top))):
            adj=scores[top]-.055*ct-.075*cr-.14*repeats
            if i>=10-p.explore: adj=adj+.20*self.h.newness[top]+.07/(1+self.h.counts[top])
            adj[order]=-np.inf
            ok=(ct<p.category_limit)&(cr<p.creator_limit)&np.isfinite(adj)
            if not ok.any(): ok=(cr<p.creator_limit)&np.isfinite(adj)
            if ok.any(): adj[~ok]=-np.inf
            j=adj.argmax()
            order.append(j)
            ct+=cats==cats[j]
            cr+=creators==creators[j]
            repeats+=topics==topics[j]
        return top[order]

    def feed(self,store,uid,sid,balanced=False,now=None):
        state=store.state(uid,sid,now)
        signals=self.signals(state)
        scores=self.score(state,signals)
        return [dict(video_id=self.ids[j],category=self.cat[j],creator=self.creator[j],
                     title=self.h.v.title.iat[j],score=float(scores[j]),
                     affinity=state["dynamic"].get(self.cat[j],0),
                     reason=f"Category affinity {state['dynamic'].get(self.cat[j],0):+.2f}, strongest base signal {max(signals,key=lambda k:signals[k][j])}")
                for j in self.rank(scores,balanced)]


if __name__=="__main__":
    from src.preprocessing.data import load
    from threadpoolctl import threadpool_limits
    import joblib
    with threadpool_limits(1):
        ranker=Ranker(*load())
        LOCAL.mkdir(exist_ok=True)
        joblib.dump(ranker.f,LOCAL/"catalogue_batch.joblib",compress=3)
        print("Rebuilt catalogue graphs and factors from synthetic history. No local sessions included.")
