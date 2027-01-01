"""Prospective synthetic continuation. Generate only after configuration lock."""
import json
import numpy as np
import pandas as pd
from src.preprocessing.data import prepare,DATA,ROOT
from src.utils.generate import TOPICS

START=pd.Timestamp("2026-04-01")
LOCK=ROOT/"config/ranking_config.json"


def future(v,e,seed=614037):
    if not LOCK.exists() or not json.loads(LOCK.read_text())["frozen"]:
        raise RuntimeError("Select and freeze on validation first")
    if e.timestamp.max()>=START:
        raise ValueError("Training extends into future period")
    rng=np.random.default_rng(seed)
    users=pd.read_csv(DATA/"synthetic_users.csv")
    history=e.groupby("user_id").video_id.agg(set)
    cats=v.category.to_numpy()
    topics=v.tags.str.split(",").str[1].str.strip().to_numpy()
    rows=[]
    for u in users.itertuples():
        seen=history[u.user_id].copy()
        dates=np.sort(rng.choice(90*86400-15*1801,14,replace=False))+np.arange(14)*1801
        for sec in dates:
            while True:
                roll=rng.random()
                cat=u.primary if roll<.50 else u.secondary if roll<.75 else rng.choice(list(TOPICS))
                topic=u.favorite_topic if cat==u.primary and rng.random()<.45 else rng.choice(TOPICS[cat].split("|"))
                j=rng.choice(np.flatnonzero((cats==cat)&(topics==topic)))
                vid=v.video_id.iat[j]
                if vid not in seen:
                    seen.add(vid)
                    break
            affinity=.83 if cat==u.primary else .60 if cat==u.secondary else .23
            length=v.duration_seconds.iat[j]
            dur=max(1,round(length*np.clip(rng.normal(affinity+.1*(topic==u.favorite_topic),.2),.01,1)))
            pct=dur/length
            like=rng.random()<.55*pct**2 and pct>=.2
            dislike=not like and rng.random()<.35*(1-pct)**2
            share=not dislike and rng.random()<.16*pct**3 and pct>=.2
            rows.append([u.user_id,vid,dur,round(pct*100,2),int(like),int(dislike),int(share),int(pct<.2),START+pd.Timedelta(seconds=int(sec))])
    df=pd.DataFrame(rows,columns="user_id video_id watch_duration watch_percentage liked disliked shared skipped timestamp".split())
    return prepare(v,df)[1]

