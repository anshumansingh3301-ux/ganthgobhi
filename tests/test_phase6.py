import os,time,json
import pytest
import numpy as np
from threadpoolctl import threadpool_limits
from src.ranking.engine import label,sample,drift,rerank,Model,Snapshot,CFG
from src.evaluation.phase6 import MODEL,START,inputs,assignment,load,OUT
from src.evaluation.lab6 import bandits
from src.behaviour.store import Store
from src.ranking.console import local


def test_labels():
    assert [label(r) for r in (None,dict(impression=True),dict(disliked=True),dict(skipped=True),{},dict(liked=True))]==[1,1,0,0,2,3]
    assert label(None,{"unknown":4})==4


def test_sample():
    ix,y=sample(np.arange(500),{5:{"liked":True},12:{"disliked":True}},np.random.default_rng(7))
    assert len(set(ix))==42 and list(y[:2])==[3,0] and (y[2:]==1).all()


def test_groups():
    with pytest.raises(ValueError):Model().fit([1,2],[3,0],[1])
    cfg=json.loads(CFG.read_text())
    assert sum(cfg["label_counts"])==cfg["rows"]
    assert all(g["last_event"]<g["cutoff"]<g["label_end"] for g in cfg["folds"])


def test_sustained():
    assert drift([0]*35+[1]*4)["changed"]
    assert not drift([0]*35+[1]*4,sensitivity="conservative")["changed"]


def test_false_positive():
    for h in ([0]*20+[1],[0,1]*20,[],[2]*20):
        assert not drift(h)["changed"]


def test_simulation():
    assert bandits(2).equals(bandits(2))
    assert set(assignment(str(i)) for i in range(50))=={0,1}


def test_diversity():
    c=np.arange(20)//10
    s=np.ones(20)
    s[-1]=-100
    order,_=rerank(s,c,c,c,np.eye(20),"balanced")
    assert len(set(order))==10 and 19 not in order and set(c[order])=={0,1}


@pytest.fixture
def db(tmp_path):
    v=load()[0].head(10)
    a=Store(v,tmp_path/"db.sqlite")
    a.create(uid="test")
    a.start("test",time.time()-200)
    yield a
    a.engine.dispose()


def test_incremental(db,monkeypatch):
    sid=db.state("test")["analytics"]["session_seconds"].keys()
    sid=next(iter(sid))
    with monkeypatch.context() as patch:
        patch.setattr(db,"_read",lambda *a:pytest.fail("unexpected replay"))
        db.record("test",sid,"like","V0001")
        db.record("test",sid,"progress","V0002",seconds=2)
        t=time.time()
        old=db.state("test",now=t)
    db.rebuild("test")
    assert db.state("test",now=t)==old


def test_cache(db):
    sid=next(iter(db.state("test")["analytics"]["session_seconds"]))
    other=Store(load()[0].head(10),db.path)
    try:
        other.record("test",sid,"like","V0001")
        assert db.state("test")["votes"]["V0001"]=="like"
    finally:other.engine.dispose()


def test_late_rollback(db):
    sid=next(iter(db.state("test")["analytics"]["session_seconds"]))
    db.record("test",sid,"dislike","V0001")
    db.record("test",sid,"like","V0001",ts=time.time()-30)
    with pytest.raises(ValueError):db.batch("test",sid,[dict(kind="like",vid="V0001"),dict(kind="oops")])
    assert db.state("test")["votes"]["V0001"]=="dislike"


@pytest.fixture(scope="module")
def snapshot():
    if os.getenv("RECMIND_INTEGRATION")!="1":pytest.skip("requires external embedding cache")
    with threadpool_limits(1):
        v,e=inputs()
        yield Snapshot(v,e,"2026-01-01"),e


def test_cutoff(snapshot):
    s,e=snapshot
    past=e[e.timestamp<s.cut]
    assert len(past)==sum(len(g[0]) for g in s.hist.values())<len(e)
    assert (s.history("U0997")[2]>0).all()
    assert s.r.h.counts.sum()==len(past)


def test_local(snapshot,db):
    s,_=snapshot
    sid=next(iter(db.state("test")["analytics"]["session_seconds"]))
    for i,k in enumerate(("hide","dislike","progress","like"),1):
        db.record("test",sid,k,f"V000{i}",seconds=int(k=="progress"))
    kw,_=local(s,db,"test")
    idx=s.candidates("NEW",**kw)[0]
    assert set(idx).isdisjoint([1,2]) and s.r.creator[0] not in s.r.creator[idx]
    s.hist.pop("NEW",None)


def test_retrieval(snapshot):
    s,_=snapshot
    uid="U0997"
    for size in [50,100,200,500]:
        idx=s.candidates(uid,size)[0]
        assert len(set(idx))==size and set(idx).isdisjoint(s.history(uid)[0])


def test_persistence(snapshot,tmp_path):
    s,_=snapshot
    x=s.features("U0997",s.candidates("U0997",50))
    assert x.shape==(50,30) and np.isfinite(x.values).all()
    m=Model.load(MODEL)
    m.save(tmp_path/"rank")
    restored=Model.load(tmp_path/"rank")
    for logistic in [False,True]:np.testing.assert_allclose(m.score(x,logistic),restored.score(x,logistic))
    assert sum(m.explain(x,0).values())==pytest.approx(m.score(x)[0])


def test_contributions():
    ex=json.loads((OUT/"phase_6_explanation.json").read_text())
    assert sum(ex["contributions"].values())+ex["adjustment"]==pytest.approx(ex["final"])
