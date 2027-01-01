import json
import numpy as np
import pandas as pd
import pytest
from src.preprocessing.data import load
from src.recommendation import embeddings as emb
from src.recommendation.semantic import Semantic,unit
from src.recommendation.neural_fusion import Six,NeuralFusion
from src.recommendation.hybrid import Hybrid
from src.evaluation.phase2 import window,CUTOFF

v,e=load()
v,e,truth,_=window(v,e,CUTOFF)
x=unit(np.random.default_rng(14).normal(size=(len(v),32)).astype("f"))


@pytest.fixture(scope="module")
def sem():
    return Semantic(v,e,x,"en",CUTOFF,True)


def test_vectors(sem):
    assert np.allclose(np.linalg.norm(x,axis=1),1)
    assert np.array_equal(sem.get_video_embedding("V0001"),x[0])
    assert "V0001" not in sem.get_semantically_similar_videos("V0001").video_id.values
    assert np.isclose(np.linalg.norm(sem.build_user_embedding("U0001")),1)


def test_fallback(sem):
    assert emb.device(False)=="cpu"
    assert not sem.build_user_embedding("NEW").any()
    assert len(sem.get_semantic_recommendations("NEW"))==10
    with pytest.raises(ValueError):
        sem.build_user_embedding("invalid")
    with pytest.raises(ValueError):
        sem.get_video_embedding("unknown")


def test_feedback(sem):
    ids,w=sem.history["U0001"]
    assert (w<0).any()
    assert not set(v.video_id.iloc[ids])&set(sem.get_semantic_recommendations("U0001").video_id)
    subset=e[e.user_id=="U0001"].copy()
    subset.loc[subset.weight<0,"weight"]=0.
    neutral=Semantic(v,subset,x,"en",CUTOFF,True)
    assert not np.allclose(neutral.build_user_embedding("U0001"),sem.build_user_embedding("U0001"))


def test_cache(tmp_path,monkeypatch):
    class Fake:
        def encode(self,lines):
            return np.ones((len(lines),4),dtype="f")/2
    monkeypatch.setattr(emb,"CACHE",tmp_path)
    sample=v.head(3).copy()
    assert emb.vectors(sample,"en","full",Fake())[1]==3
    assert emb.vectors(sample,"en","full",Fake())[1]==0
    sample.loc[0,"description"]="changed"
    assert emb.vectors(sample,"en","full",Fake())[1]==1


def test_no_future_data():
    with pytest.raises(ValueError):
        Semantic(v,e,x,"en",pd.Timestamp("2025-01-01"))
    later=v.copy()
    later.loc[1,"upload_date"]=CUTOFF
    with pytest.raises(ValueError):
        Semantic(later,e,x,"en",CUTOFF)


def test_fusion(sem):
    f=NeuralFusion(Hybrid(v,e),sem)
    for cfg in [Six(),Six(strategy="rrf"),Six(strategy="adaptive",penalty=.5,cap=3,explore=.1,floor=0)]:
        rows=f.recommend("U0001",cfg)
        ids=[r["video_id"] for r in rows]
        assert len(set(ids))==10
        assert not set(ids)&set(e[e.user_id=="U0001"].video_id)
        for r in rows:
            assert sum(r["contributions"].values())+r["adjustment"]==pytest.approx(r["score"])
        if cfg.cap==3:
            assert pd.Series([r["category"] for r in rows]).value_counts().max()<=3
        assert f.explain("U0001",ids[0],cfg)["semantic_evidence"]["matches"]
    assert len(f.recommend("NEW",Six()))==10
    with pytest.raises(ValueError):
        Six(weights=[0]*6)


def test_fresh_holdout():
    from src.evaluation.future4 import START,LOCK
    assert json.loads(LOCK.read_text())["frozen"]
    fresh=pd.read_csv(emb.OUT/"phase_4_future_synthetic.csv",parse_dates=["timestamp"])
    _,old=load()
    assert len(fresh)==14000 and fresh.user_id.nunique()==1000
    assert old.timestamp.max()<START<=fresh.timestamp.min()
    assert fresh.timestamp.max()<pd.Timestamp("2026-04-01")
    assert not pd.concat([old,fresh]).duplicated(["user_id","video_id"]).any()
    assert fresh.watch_duration.le(fresh.video_id.map(v.set_index("video_id").duration_seconds)).all()
