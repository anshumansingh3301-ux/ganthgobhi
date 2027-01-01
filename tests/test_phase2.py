import numpy as np
import pandas as pd
import pytest
from scipy.sparse import csr_matrix
from src.preprocessing.data import load
from src.recommendation.collaborative import Collaborative, Weights, graph, solve_rows
from src.evaluation.phase2 import VALID, CUTOFF, window, fit, predict, MODES

v,e = load()


@pytest.fixture(scope="module")
def model():
    return Collaborative(v,e).fit_knn("user").fit_knn("item").fit_als(dims=16,iterations=2)


def test_weights_repeats_and_missing():
    sample = e.iloc[:4].copy()
    sample["user_id"] = "A"
    sample["video_id"] = ["V0001","V0001","V0002","V0003"]
    sample["watch_percentage"] = 100
    sample["liked"] = sample["shared"] = [1,0,0,0]
    sample["skipped"] = [0,0,1,1]
    sample["disliked"] = [0,0,0,1]
    m = Collaborative(v,sample)
    assert np.allclose(m.raw[0,:4].toarray(), [[6.5,-2,-5,0]])
    assert m.seen.nnz == 3 and m.seen[0,3] == 0
    assert np.isclose(np.linalg.norm(m.x.data),1)
    assert Weights(like=7).score(sample).iloc[0] == 14


def test_shrinkage_and_overlap():
    x = csr_matrix([[1.,1.,-5.],[1.,0.,-5.],[0.,0.,-5.]])
    assert graph(x,2,1,5)[0,1] == pytest.approx(1/np.sqrt(2)/6)
    assert graph(x,2,2,5).nnz == 0
    assert graph(x,2,1,0)[2].nnz == 0


@pytest.mark.parametrize("mode", ["user","item"])
def test_neighbors(model,mode):
    rows = model.similar(mode,0,25)
    assert 0 < len(rows) <= 25 and rows.similarity.is_monotonic_decreasing
    assert rows.iloc[:,0].is_unique
    assert ("U0001" if mode=="user" else "V0001") not in rows.iloc[:,0].values
    assert model.graphs[mode].diagonal().sum() == 0


@pytest.mark.parametrize("mode", ["user","item","als"])
def test_ranking(model,mode):
    for uid in model.users[:10]:
        rec = model.recommend(mode,uid,10)
        assert len(rec)==10 and rec.video_id.is_unique
        assert not set(rec.video_id).intersection(e[e.user_id==uid].video_id)
        assert rec[rec.source==mode].score.is_monotonic_decreasing
        assert "contribution" in model.explain(mode,uid,rec.video_id.iloc[0])
    assert model.recommend(mode,"NEW",10).source.eq("popularity").all()
    bad = e[e.disliked==1].iloc[0]
    assert "Excluded" in model.explain(mode,bad.user_id,bad.video_id)
    with pytest.raises(ValueError):
        model.recommend(mode,"nobody",1)
    with pytest.raises(ValueError):
        model.explain(mode,"U0001","nothing")


def test_als_negative_confidence():
    y = np.ones((2,1),dtype="f")
    x = csr_matrix([[1.,0.],[1.,-5.]],dtype="f")
    a,b = solve_rows(x,y,1.,2.)
    assert a[0] > b[0] > 0


def test_persistence_and_reproducibility(model,tmp_path):
    path = tmp_path/"model.joblib"
    model.save(path)
    loaded = Collaborative.load(path)
    assert loaded.get_als_recommendations("U0001").equals(model.get_als_recommendations("U0001"))
    loaded.fit_als(dims=16,iterations=2)
    assert np.allclose(model.user_factors,loaded.user_factors)
    assert np.allclose(model.item_factors,loaded.item_factors)


def test_temporal_isolation():
    valid = window(v,e,VALID,CUTOFF)
    test = window(v,e,CUTOFF)
    assert valid[1].timestamp.max() < VALID and test[1].timestamp.max() < CUTOFF
    assert valid[3]+len(valid[1]) == len(test[1]) == 37475
    assert valid[2] == window(v,e[e.timestamp<CUTOFF],VALID)[2]
    later = v.copy()
    later.loc[0,"upload_date"] = CUTOFF + pd.Timedelta(days=1)
    catalog,train,truth,_ = window(later,e,CUTOFF)
    assert "V0001" not in catalog.video_id.values and "V0001" not in train.video_id.values
    assert all("V0001" not in group for group in truth.values())
    for mode in MODES:
        model = fit(mode,catalog,train,{"iterations":1} if mode=="als" else {})
        rec,_ = predict(mode,model,"U0001")
        assert "V0001" not in rec and not set(rec).intersection(train[train.user_id=="U0001"].video_id)


def test_invalid(model):
    with pytest.raises(ValueError):
        model.get_similar_items("bad")
    with pytest.raises(ValueError):
        model.get_similar_users("U0001",0)
    with pytest.raises(ValueError):
        model.get_als_recommendations("U0001",-1)


def test_sparse_no_neighbors():
    few = e.iloc[:1].copy()
    few["disliked"] = 1
    m = Collaborative(v,few).fit_knn("user").fit_knn("item").fit_als(iterations=1)
    for mode in ("user","item","als"):
        rec = m.recommend(mode,few.user_id.iloc[0],10)
        assert rec.source.eq("popularity").all()
        assert few.video_id.iloc[0] not in rec.video_id.values
