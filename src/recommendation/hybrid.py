"""Query-local candidate fusion. No held-out events or labels are stored here."""
import json
from dataclasses import dataclass, replace
import numpy as np
import pandas as pd
from sklearn.preprocessing import normalize
from src.evaluation.phase2 import fit, predict, OUT, ROOT, MODES

KEYS = ("content","item","user","als","popularity")
DEFAULT = (.35,.30,.20,.10,.05)
CONFIG = ROOT/"config/hybrid_weights.json"


def valid_weights(values):
    if isinstance(values, dict):
        if set(values) != set(KEYS):
            raise ValueError(f"Specify {KEYS}")
        values = [values[k] for k in KEYS]
    w = np.asarray(values,dtype=float)
    if w.shape != (5,) or not np.isfinite(w).all() or min(w)<0 or max(w)==0:
        raise ValueError("Supply five finite nonnegative weights with positive total")
    w = w/w.max()
    return w/w.sum()


@dataclass(frozen=True)
class Settings:
    w: tuple = DEFAULT
    strategy: str = "weighted"
    pool: int = 50
    thresholds: tuple = (5,20,40)
    diversity: float = 0.
    exploration: float = 0.
    seed: int = 7445
    rare: int = 5

    def __post_init__(self):
        valid_weights(self.w)
        a,b,c = self.thresholds
        if not 0<a<b<c or self.strategy not in ("weighted","rrf","adaptive"):
            raise ValueError("Check strategy or thresholds")
        if type(self.pool)!=int or self.pool<10 or not 0<=self.diversity<=1 or not 0<=self.exploration<=1:
            raise ValueError("Pool must be >=10, controls in [0,1]")


def scale(a):
    a = np.asarray(a,float)
    ok = np.isfinite(a)
    out = np.zeros_like(a)
    if ok.any():
        lo,hi = a[ok].min(),a[ok].max()
        out[ok] = (a[ok]-lo)/(hi-lo) if hi>lo else float(hi>0)
    return out


def adaptive(w,n,thresholds):
    a,b,c = thresholds
    if n==0:
        return valid_weights(w*[1,0,0,0,1]) if w[0]+w[4] else w
    mult = ([2,.2,.2,.1,3] if n<a else [1.6,.7,.7,.5,1.5] if n<b
            else [1,1,1,1,1] if n<c else [.8,1.3,1.2,1.4,.6])
    return valid_weights(w*mult)


def reciprocal(ranks):
    return np.where(ranks>0,61/(60+ranks),0.)


def weighted(values,w):
    return values*w


def select(scores,cats,creators,n,strength):
    """Greedy MMR with maximum pairwise categorical redundancy."""
    if not strength:
        order = np.argsort(-scores,kind="stable")[:n]
        return order,scores[order]
    redundant = np.zeros(len(scores))
    order, final = [],[]
    for _ in range(min(n,len(scores))):
        s = (1-strength)*scores-strength*redundant
        s[order] = -np.inf
        j = int(s.argmax())
        order.append(j)
        final.append(s[j])
        redundant = np.maximum(redundant,.6*(cats==cats[j])+.4*(creators==creators[j]))
    return np.array(order,dtype=int),np.array(final)


class Hybrid:
    def __init__(self,v,e,settings=Settings()):
        self.v = v.reset_index(drop=True)
        self.ids = pd.Index(v.video_id)
        self.categories = v.category.to_numpy()
        self.creators = v.creator_id.to_numpy()
        self.counts = e.video_id.value_counts().reindex(self.ids,fill_value=0).to_numpy()
        self.newness = v.upload_date.rank(pct=True).to_numpy()
        self.config = settings
        configs = json.loads((OUT/"phase_2_summary.json").read_text())["configs"]
        self.models = {k:fit(k,self.v,e,configs.get(k,{})) for k in MODES}
        self.cb = self.models["content"]
        self.sessions = {}
        self.last_action = {}
        self.preferences = {}

    def update_model_weights(self,weights):
        self.config = replace(self.config,w=tuple(valid_weights(weights)))

    def feedback(self,uid,vid,action,pct):
        self.cb.user(uid)
        j = self.cb.video(vid)
        if not 0<=pct<=100 or action not in ("watch","like","dislike","skip","hide","percent"):
            raise ValueError("Use watch/like/dislike/skip/hide and 0-100")
        if action=="percent":
            action = self.last_action.get((uid,j),"watch")
        self.last_action[uid,j] = action
        value = {"skip":-.5,"dislike":-2,"hide":-3}.get(action,pct/100+(action=="like"))
        self.sessions.setdefault(uid,{})[j] = value

    def candidates(self,uid,pool):
        i = self.cb.user(uid)
        history = self.sessions.get(uid,{})
        seen = [] if i is None else self.cb.seen[i].indices.tolist()
        allowed = np.ones(len(self.ids),bool)
        allowed[seen+list(history)] = False
        x = self.cb.x
        profile = x[0]*0 if i is None else self.cb.profile[i].copy()
        for j,val in history.items():
            profile = profile + x[j]*val*.65
        pref = self.preferences.get(uid)
        if pref:
            group = np.where(self.categories==pref)[0]
            if not len(group):
                raise ValueError("Unknown category")
            from scipy.sparse import csr_matrix
            profile = profile + normalize(csr_matrix(x[group].sum(axis=0)))
        raw = [(x @ normalize(profile).T).toarray().ravel()]
        raw.extend(self.models[k].scores(k,i) if i is not None else np.zeros(len(self.ids))
                   for k in KEYS[1:4])
        raw.append(self.cb.pop)
        positions = []
        for a in raw:
            valid = np.flatnonzero(allowed & np.isfinite(a) & (a>0))
            positions.append(valid[np.argsort(-a[valid],kind="stable")[:pool]])
        idx = np.unique(np.concatenate(positions))
        ranks = np.zeros((len(idx),5),dtype=np.int32)
        for col,ids in enumerate(positions):
            ranks[np.searchsorted(idx,ids),col] = np.arange(1,len(ids)+1)
        return idx,ranks,np.column_stack([a[idx] for a in raw]),len(seen)+len(history)

    def fuse(self,pack,cfg,n=10,detail=False):
        idx,r,raw,size = pack
        w = valid_weights(cfg.w)
        if cfg.strategy=="adaptive":
            w = adaptive(w,size,cfg.thresholds)
        r = np.where(r<=cfg.pool,r,0)
        active = (r>0).any(axis=0) & (w>0)
        fallback = not active.any()
        if fallback:
            active[-1] = True
            w = np.array([0.,0.,0.,0.,1.])
        w = valid_weights(w*active)
        keep = (r[:,active]>0).any(axis=1)
        ids,r,raw = idx[keep],r[keep],raw[keep]
        if cfg.strategy=="rrf":
            values = reciprocal(r)
        else:
            values = np.column_stack([scale(np.where(r[:,j]>0,raw[:,j],np.nan)) for j in range(5)])
        applied = np.broadcast_to(w,values.shape).copy()
        if cfg.strategy=="adaptive":
            applied[self.counts[ids]<cfg.rare,0] *= 2
            applied /= applied.sum(axis=1,keepdims=True)
        parts = weighted(values,applied)
        base = parts.sum(axis=1)
        explore = np.zeros(len(ids))
        if cfg.exploration:
            rng = np.random.default_rng(cfg.seed)
            discovery = .45*self.newness[ids]+.35/(1+self.counts[ids])+.2*rng.random(len(ids))
            explore = cfg.exploration*(discovery-base)
        chosen, final = select(base+explore,self.categories[ids],self.creators[ids],n,cfg.diversity)
        if not detail:
            return ids[chosen]
        original = np.argsort(np.argsort(-base,kind="stable"))
        return [dict(video_id=self.ids[ids[j]],title=self.v.title.iat[ids[j]],rank=t+1,
                     original_rank=int(original[j]+1),score=float(final[t]),base=float(base[j]),
                     exploration=float(explore[j]),mmr=float(final[t]-base[j]-explore[j]),
                     contributions=dict(zip(KEYS,parts[j].tolist())),
                     weights=dict(zip(KEYS,applied[j].tolist())),fallback=fallback)
                for t,j in enumerate(chosen)]

    def get_hybrid_recommendations(self,user_id,top_n=10):
        if type(top_n)!=int or top_n<=0:
            raise ValueError("Positive top_n required")
        rows = self.fuse(self.candidates(user_id,self.config.pool),self.config,top_n,True)
        return pd.DataFrame(rows,columns=["video_id","title","rank","original_rank","score","base",
                                          "exploration","mmr","contributions","weights","fallback"])

    def get_hybrid_scores(self,user_id):
        return self.get_hybrid_recommendations(user_id,len(self.ids))

    def explain_hybrid_recommendation(self,user_id,video_id):
        j = self.cb.video(video_id)
        rows = self.get_hybrid_scores(user_id)
        if rows.empty or video_id not in rows.video_id.values:
            return {"reason":"Excluded or outside the candidate pool."}
        info = rows.loc[rows.video_id==video_id].iloc[0].to_dict()
        key = max(info["contributions"],key=info["contributions"].get)
        reasons = dict(content="Your profile matches this video's text",
                       user="Similar users contributed positive feedback",
                       item="Co-watch patterns link this to your history",
                       als="Your learned factors align with this video",
                       popularity="Positive engagement across viewers supports this pick")
        reason = reasons[key] if info["base"]>0 else "Discovery or a tied candidate"
        if info["fallback"]:
            reason += " (popularity fallback)"
        info["reason"] = f"{reason}. Category: {self.categories[j]}. Rank {info['original_rank']} to {info['rank']}."
        return info

    def compare_recommendation_models(self,user_id):
        self.cb.user(user_id)
        result = {k:pd.Series(predict(k,m,user_id)[0]) for k,m in self.models.items()}
        result["hybrid"] = self.get_hybrid_recommendations(user_id).get("video_id",pd.Series(dtype=str))
        return pd.DataFrame(result)
