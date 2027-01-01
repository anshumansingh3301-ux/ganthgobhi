import time,json
import pandas as pd
import pytest
from sqlalchemy import inspect,select,func
from src.preprocessing.data import load
from src.behaviour.store import Store,M,events,DEV
from src.behaviour.features import Policy,reduce_events,DAY,TYPES
from src.behaviour.ranker import Ranker
from src.evaluation.phase5 import replay
from src.behaviour.console import reset_experiment

v,e=load()
T=int(time.time())-60
V="V0001"
D=int(v.duration_seconds.iat[0])


@pytest.fixture
def db(tmp_path):
    path=tmp_path/"test.sqlite"
    assert path!=DEV
    s=Store(v,path)
    s.create(["Gaming"],"L1")
    s.test=s.start("L1",T)
    yield s
    s.engine.dispose()


@pytest.fixture(scope="module")
def r():
    return Ranker(v,e)


def test_schema(db):
    assert set(inspect(db.engine).get_table_names())==set(M.tables)
    assert inspect(db.engine).get_indexes("interaction_events")
    assert len(inspect(db.engine).get_foreign_keys("interaction_events"))>=4


def test_reopen(db):
    db.record("L1",db.test,"like",V)
    other=Store(v,db.path)
    assert other.state("L1")["votes"]=={V:"like"}
    other.engine.dispose()


def test_retry_and_conflict(db):
    assert db.record("L1",db.test,"like",V,eid="once")
    assert not db.record("L1",db.test,"like",V,eid="once")
    with pytest.raises(ValueError): db.record("L1",db.test,"dislike",V,eid="once")


def test_transaction(db):
    with pytest.raises(ValueError):
        db.batch("L1",db.test,[dict(kind="like",vid=V),dict(kind="bad")])
    assert not db.state("L1")["votes"]


def test_late_session(db):
    db.record("L1",db.test,"session_end",ts=T+40)
    db.record("L1",db.test,"unlike",V,ts=T+20)
    db.record("L1",db.test,"like",V,ts=T+10)
    assert db.state("L1")["votes"][V]=="unlike"
    with pytest.raises(ValueError): db.record("L1",db.test,"share",V,ts=T+41)
    with pytest.raises(ValueError): db.record("L1",db.test,"like",V,ts=T-1)
    assert db.state("L1")["analytics"]["session_seconds"][db.test]==40


def test_counter(db):
    for kind,seconds in [("play",0),("progress",10),("progress",10),("pause",10),("progress",20),
                         ("seek",0),("resume",0),("progress",15),("replay",0),("progress",9)]:
        db.record("L1",db.test,kind,V,seconds=seconds,**({"seek_to":D} if kind=="seek" else {}))
    a=db.state("L1")["analytics"]
    assert a["watch_seconds"]==15 and a["replay_rate"]==1
    assert a["watch_percentage"]==pytest.approx(1500/D)
    with pytest.raises(ValueError): db.record("L1",db.test,"progress",V,seconds=D+1)


def test_ctr(db):
    for kind in ("impression","click","click","impression"):
        db.record("L1",db.test,kind,V,position=1)
    a=db.state("L1")["analytics"]
    assert a["ctr"]==.5 and a["clicks"]==2 and a["views"]==0


def test_normalized_unknown_and_decay(db):
    a=db.state("L1")
    assert a["dynamic"]=={"Gaming":1}
    db.record("L1",db.test,"like","V0501",ts=T+1)
    first=db.state("L1",now=T+3)
    db.record("L1",db.test,"like","V0501",ts=T+4)
    later=db.state("L1",now=T+5)
    assert first["dynamic"]["Technology"]==pytest.approx(later["dynamic"]["Technology"],abs=.0001)
    assert not later["shift"]
    assert db.state("L1",now=T)["dynamic"]==a["dynamic"]
    with pytest.raises(ValueError): db.state("other")


def test_time_decay(db):
    rows=[dict(sid="s",ts=T-90*DAY,kind="like",vid=V),dict(sid="s",ts=T,kind="like",vid="V0501")]
    a=reduce_events(rows,db.catalog,T,"s")
    assert a["long"]["Gaming"]==pytest.approx(1/3)
    assert "Gaming" not in a["short"]
    assert a["short"]=={"Technology":1}


def test_shift(db):
    for vid in ("V0501","V0502"):
        db.record("L1",db.test,"like",vid)
    assert "Technology" in db.detect_interest_shift("L1")
    assert db.get_short_term_interests("L1")["Technology"]>0


def test_cache_refresh(db,r):
    before=r.feed(db,"L1",db.test)
    vid=before[0]["video_id"]
    db.show_feed("L1",db.test,before,"relevance")
    db.record("L1",db.test,"dislike",vid)
    after=r.feed(db,"L1",db.test)
    assert vid not in [row["video_id"] for row in after]
    assert len(db.feeds("L1"))==1


def test_hidden(db,r):
    top=r.feed(db,"L1",db.test)[0]
    db.record("L1",db.test,"hide",top["video_id"])
    assert all(row["creator"]!=top["creator"] for row in r.feed(db,"L1",db.test,True))
    db.record("L1",db.test,"unhide",top["video_id"])
    assert not db.state("L1")["creators"][top["creator"]]["hidden"]


def test_guest(db,r):
    u=db.create()
    sid=db.start(u)
    assert db.get_dynamic_user_profile(u)=={}
    assert len(r.feed(db,u,sid))==10
    with pytest.raises(ValueError): db.record(u,db.test,"like",V)


def test_export_and_delete(db,tmp_path):
    other=db.create()
    db.record("L1",db.test,"search",query="example")
    path=tmp_path/"private.json"
    db.export("L1",path)
    assert json.loads(path.read_text())["search_history"][0]["query"]=="example"
    with pytest.raises(ValueError): db.delete("L1","no")
    db.delete("L1","DELETE L1")
    assert db.list_users()==[other]
    with db.engine.connect() as c:
        for t in M.tables.values():
            if "uid" in t.c: assert not c.scalar(select(func.count()).select_from(t).where(t.c.uid=="L1"))


def test_prune(db):
    sid=db.start("L1",T-10*DAY)
    db.record("L1",sid,"hide",V,ts=T-9*DAY)
    db.record("L1",sid,"session_end",ts=T-8*DAY)
    db.delete("L1","DELETE L1",days=5)
    assert len(db.list_sessions("L1"))==1
    assert db.state("L1")["creators"][v.creator_id.iat[0]]["hidden"]


def test_experiment_guard():
    with pytest.raises(ValueError): reset_experiment("../development","RESET ../development")


def test_validation(db):
    for k,args in [("play",dict(vid="bad")),("progress",dict(vid=V,seconds=float("nan"))),
                   ("seek",dict(vid=V,seek_to=-1)),("search",dict(query="")),("impression",dict(vid=V)),
                   ("like",dict(vid=V,ts=time.time()+999)),("like",dict(vid=V,position=-1))]:
        with pytest.raises(ValueError): db.record("L1",db.test,k,**args)


def test_no_future_leakage(r):
    from src.evaluation.phase5 import OUT
    stream=pd.read_csv(OUT/"phase_4_future_synthetic.csv",parse_dates=["timestamp"])
    rows=stream[stream.user_id=="U0001"].head(2).copy()
    a=replay(r,e,rows,Policy(),["U0001"])
    rows.loc[rows.index[1],"disliked"]=1
    rows.loc[rows.index[1],"video_id"]="V5000"
    b=replay(r,e,rows,Policy(),["U0001"])
    assert all((i==j).all() for i,j in zip(a.ids,b.ids))
    assert len(a)==14
