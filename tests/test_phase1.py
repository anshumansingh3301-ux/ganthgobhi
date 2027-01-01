import pandas as pd
import pytest
from scipy.sparse import issparse
from sklearn.metrics.pairwise import cosine_similarity
from src.preprocessing.data import load, prepare, DATA
from src.recommendation.engine import Engine
from src.evaluation.metrics import split, CUTOFF

v, e = load()
m = Engine(v, e)


def test_integrity():
    users = pd.read_csv(DATA/"synthetic_users.csv")
    assert users.user_id.is_unique and len(users) == 1000
    assert set(users.user_id) == set(e.user_id)
    assert len(v) == v.title.nunique() == v.video_id.nunique() == 5000
    assert len(e) == 50000 and not e.duplicated(["user_id", "video_id"]).any()
    assert v.category.value_counts().eq(500).all()
    assert (e.groupby("user_id").timestamp.diff().dropna().dt.total_seconds() >= 1801).all()
    assert e.watch_duration.le(e.video_id.map(v.set_index("video_id").duration_seconds)).all()


def test_cleaning():
    raw = v.copy()
    raw.loc[0, "description"] = None
    clean, events = prepare(raw, pd.concat([e.head(), e.head()]))
    assert clean.description.iloc[0] == "" and len(events) == 5
    with pytest.raises(ValueError):
        prepare(v, e.head().assign(watch_duration=-1))


def test_recommendations():
    assert issparse(m.x) and issparse(m.profile)
    rec = m.get_user_recommendations("U0001")
    assert len(rec) == 10 and rec.video_id.is_unique and rec.score.between(0,1).all()
    assert rec.category.value_counts().max() <= 7
    assert rec.equals(m.get_user_recommendations("U0001"))
    assert "matching terms" in m.explain_recommendation("U0001", rec.video_id.iloc[0])


def test_history_exclusion():
    for uid in m.users[:50]:
        history = e[e.user_id == uid]
        assert not m.get_user_recommendations(uid).video_id.isin(history.video_id).any()
    bad = e[e.disliked == 1].iloc[0]
    assert bad.weight < 0
    assert "Excluded" in m.explain_recommendation(bad.user_id, bad.video_id)


def test_similarity():
    s = m.get_similar_videos("V0001")
    assert "V0001" not in s.video_id.values and s.video_id.is_unique
    assert s.score.is_monotonic_decreasing
    assert s.score.iloc[0] == pytest.approx(cosine_similarity(m.x[0], m.x[m.video(s.video_id.iloc[0])])[0,0])


def test_guest():
    assert m.get_user_interests("NEW").empty
    rec = m.get_user_recommendations("NEW")
    assert len(rec) == 10 and rec.method.eq("popularity").all()


def test_invalid():
    with pytest.raises(ValueError):
        m.get_user_recommendations("UNKNOWN")
    with pytest.raises(ValueError):
        m.get_similar_videos("V9999")
    with pytest.raises(ValueError):
        m.get_similar_videos("V0001", 0)


def test_no_future_leakage():
    future = v.copy()
    future.loc[0, "upload_date"] = CUTOFF
    assert "V0001" not in split(future, e)[0].video_id.values
    catalog, train, test = split(v, e)
    assert train.timestamp.max() < CUTOFF <= test.timestamp.min()
    assert len(train) + len(test) == len(e)
    assert not train.index.intersection(test.index).size
    changed = e.copy()
    changed.loc[test.index, "weight"] = 1000
    before = Engine(catalog, train)
    after = Engine(catalog, split(v, changed)[1])
    assert (before.profile != after.profile).nnz == 0
    assert (before.pop == after.pop).all()
    assert before.seen.nnz == len(train)
