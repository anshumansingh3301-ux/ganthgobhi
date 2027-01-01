from dataclasses import replace
import json
import joblib
import numpy as np
import pandas as pd
import pytest
from src.preprocessing.data import load
from src.evaluation.phase2 import VALID,CUTOFF,window
from src.recommendation.hybrid import (Hybrid,Settings,valid_weights,scale,select,weighted,
    adaptive,reciprocal,DEFAULT,CONFIG,KEYS)
from src.recommendation.simulator import presets

v,e=load()


@pytest.fixture(scope="module")
def model():
    return Hybrid(v,e)


@pytest.fixture
def h(model):
    model.config=Settings()
    model.sessions.clear()
    model.preferences.clear()
    return model


def test_normalization():
    assert np.allclose(scale([-3,-2,-1,np.nan,np.inf]),[0,.5,1,0,0])
    assert np.allclose(scale([3,3]),[1,1])
    assert not scale([0,0]).any()
    assert not scale([np.nan,-np.inf]).any()


def test_weight_checks(h):
    for values in ([0]*5,[-1,1,1,1,1],[np.nan]*5,[1,2],{"item":1}):
        with pytest.raises(ValueError):
            h.update_model_weights(values)
    h.update_model_weights(dict(zip(KEYS,[1,1,1,1,1])))
    assert np.allclose(h.config.w,.2)
    assert np.isclose(valid_weights([1e308]*5).sum(),1)


def test_fusion():
    w=valid_weights(DEFAULT)
    assert np.isclose(weighted([1,.5,.25,0,0],w).sum(),.55)
    assert np.allclose(reciprocal(np.array([1,2,0])),[1,61/62,0])
    assert adaptive(w,2,(5,20,40))[0]>adaptive(w,15,(5,20,40))[0]>w[0]
    assert adaptive(w,50,(5,20,40))[1]>w[1]
    assert np.allclose(adaptive(w,25,(5,20,40)),w)


@pytest.mark.parametrize("mode",["weighted","adaptive","rrf"])
def test_merge_exclusions_and_cache(h,mode):
    cfg=Settings(strategy=mode,pool=25)
    h.config=cfg
    small=h.candidates("U0001",25)
    big=h.candidates("U0001",100)
    assert len(np.unique(small[0]))==len(small[0])<=125
    assert np.array_equal(h.fuse(small,cfg),h.fuse(big,cfg))
    assert np.array_equal(h.fuse(small,cfg),h.fuse(small,cfg))
    rec=h.get_hybrid_scores("U0001")
    assert rec.video_id.is_unique and len(rec)>=10
    assert set(rec.video_id).isdisjoint(e[e.user_id=="U0001"].video_id)
    assert rec.score.is_monotonic_decreasing


def test_disabled_pool(h):
    h.update_model_weights([0,0,0,0,1])
    rec=h.get_hybrid_recommendations("U0001")
    assert rec.video_id.tolist()==h.compare_recommendation_models("U0001").popularity.tolist()


def test_cold_and_new_video(h):
    h.config=Settings(strategy="adaptive")
    assert h.get_hybrid_recommendations("NEW").weights.iloc[0]["popularity"]==1
    h.preferences["NEW"]="Gaming"
    assert h.get_hybrid_recommendations("NEW").weights.iloc[0]["content"]>0
    idx,r,raw,n=h.candidates("U0001",50)
    j=idx[np.argmax(raw[:,0])]
    old=h.counts[j]
    try:
        h.counts[j]=0
        row=h.explain_hybrid_recommendation("U0001",h.ids[j])
        assert row["weights"]["content"]>adaptive(valid_weights(DEFAULT),n,h.config.thresholds)[0]
    finally:
        h.counts[j]=old


def test_mmr_and_explanation(h):
    idx,_=select(np.array([1,.99,.8]),np.array([0,0,1]),np.array([1,1,2]),3,.6)
    assert idx.tolist()==[0,2,1]
    h.config=presets()["Discovery-focused"]
    rec=h.get_hybrid_recommendations("U0001")
    assert rec.equals(h.get_hybrid_recommendations("U0001"))
    for _,row in rec.head(3).iterrows():
        ex=h.explain_hybrid_recommendation("U0001",row.video_id)
        assert ex["score"]==pytest.approx(sum(ex["contributions"].values())+ex["exploration"]+ex["mmr"])
        assert ex["rank"]==row["rank"] and ex["score"]==pytest.approx(row.score)
        assert sum(ex["weights"].values())==pytest.approx(1)


@pytest.mark.parametrize("action",["watch","like","dislike","skip","hide"])
def test_live(h,action):
    before=h.get_hybrid_recommendations("U0001")
    target=before.video_id.iloc[0]
    h.feedback("U0001",target,action,70)
    assert target not in h.get_hybrid_recommendations("U0001").video_id.values
    assert (h.sessions["U0001"][h.cb.video(target)]<0)==(action in ("dislike","skip","hide"))
    assert len(e)==50000 and target not in e[e.user_id=="U0001"].video_id.values


def test_roundtrip(h,tmp_path):
    h.config=presets()["Optimized Hybrid"]
    path=tmp_path/"hybrid.joblib"
    joblib.dump(h,path)
    restored=joblib.load(path)
    assert restored.get_hybrid_recommendations("U0001").equals(h.get_hybrid_recommendations("U0001"))
    assert json.loads(CONFIG.read_text())["optimized"]["strategy"]==restored.config.strategy


def test_cutoff_scope():
    future=v.copy()
    future.loc[0,"upload_date"]=VALID
    cat,train,truth,_=window(future,e,VALID,CUTOFF)
    assert truth==window(future,e[e.timestamp<CUTOFF],VALID)[2]
    h=Hybrid(cat,train)
    assert "V0001" not in h.ids and train.timestamp.max()<VALID
    assert h.counts.sum()==len(train)
    assert h.cb.seen.nnz==len(train)
    assert h.models["als"].seen.nnz==len(train)
    assert all(vid in cat.video_id.values for vid in h.get_hybrid_scores("U0001").video_id)


def test_bad_inputs(h):
    with pytest.raises(ValueError):
        h.get_hybrid_recommendations("missing")
    with pytest.raises(ValueError):
        h.feedback("NEW","V0001","like",101)
    with pytest.raises(ValueError):
        replace(h.config,diversity=-1)
    with pytest.raises(ValueError):
        h.explain_hybrid_recommendation("NEW","V9999")

def test_percent_retains_like_and_user_scope(h):
    h.feedback("U0001","V2959","like",100)
    h.feedback("U0001","V2959","percent",70)
    assert h.sessions["U0001"][h.cb.video("V2959")]==pytest.approx(1.7)
    assert "U0002" not in h.sessions
