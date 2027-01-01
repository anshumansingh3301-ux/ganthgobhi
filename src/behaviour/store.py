"""Local SQLAlchemy Core event store. UTC timestamps are Unix seconds."""
import json,re,time,uuid
from collections import OrderedDict
from src.behaviour.features import Accumulator
from pathlib import Path
from sqlalchemy import (create_engine,event,MetaData,Table,Column as C,Integer as I,
                        String as S,Float as F,JSON,ForeignKey,select,Index,func)
from src.preprocessing.data import ROOT
from src.behaviour.features import reduce_events,Policy,TYPES

LOCAL=ROOT/".local"
DEV=LOCAL/"development.sqlite"
M=MetaData()
def pk(name): return C(name,S(80),primary_key=True)
def ref(name,to,nullable=False): return C(name,S(80),ForeignKey(to,ondelete="CASCADE"),nullable=nullable,index=True)
def owner(): return ref("uid","users.uid")
def session_ref(): return ref("sid","viewing_sessions.sid")
def video_ref(optional=False): return ref("vid","videos.vid",optional)
def token(): return uuid.uuid4().hex

schema=Table("schema_migrations",M,C("version",I,primary_key=True))
users=Table("users",M,pk("uid"),C("preferences",JSON),C("created",F))
videos=Table("videos",M,pk("vid"),C("category",S(80)),C("creator",S(80)),C("duration",I))
versions=Table("model_versions",M,pk("version"),C("created",F))
sessions=Table("viewing_sessions",M,pk("sid"),owner(),C("started",F),C("ended",F))
assign=Table("experiment_assignments",M,pk("aid"),owner(),C("experiment",S(80)),C("variant",S(80)))
events=Table("interaction_events",M,C("seq",I,primary_key=True),C("eid",S(80),unique=True,nullable=False),
             owner(),session_ref(),video_ref(True),C("ts",F,nullable=False),C("kind",S(40),nullable=False),
             C("seconds",F),C("duration",I),C("position",I),C("source",S(80)),
             ref("version","model_versions.version"),C("experiment",S(80)),C("query",S(300)),C("seek_to",F))
Index("timeline",events.c.uid,events.c.ts,events.c.seq)
def snapshot(name):
    return Table(name,M,C("id",I,primary_key=True),owner(),C("payload",JSON))
watch=snapshot("watch_history")
votes=snapshot("likes_dislikes")
creators=snapshot("creator_preferences")
profiles=snapshot("user_interest_profiles")
searches=Table("search_history",M,ref("eid","interaction_events.eid"),owner(),C("query",S(300)))
impressions=Table("recommendation_impressions",M,ref("eid","interaction_events.eid"),owner(),video_ref(),C("position",I))
results=Table("recommendation_results",M,pk("rid"),owner(),session_ref(),C("ts",F),C("ranking",JSON))
rules=Table("retained_hides",M,C("id",I,primary_key=True),owner(),C("creator",S(80)),C("ts",F))
revisions=Table("profile_revisions",M,C("uid",S(80),ForeignKey("users.uid",ondelete="CASCADE"),primary_key=True),C("revision",S(40)))
MIGRATIONS=[[schema,users,videos,versions,sessions,assign,events],[watch,votes,creators,profiles,searches,impressions,results],[rules],[revisions]]


def migrate(engine):
    with engine.begin() as db:
        schema.create(db,checkfirst=True)
        done=set(db.scalars(select(schema.c.version)))
        for n,tables in enumerate(MIGRATIONS,1):
            if n not in done:
                M.create_all(db,tables=tables)
                db.execute(schema.insert().values(version=n))


def valid(value):
    if not isinstance(value,str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,80}",value):
        raise ValueError("Invalid identifier")
    return value


def timestamp(ts):
    ts=time.time() if ts is None else ts
    if type(ts) not in (float,int) or not 0<=ts<=time.time()+1:
        raise ValueError("Expected a UTC Unix timestamp, no future events")
    return float(ts)


class Store:
    def __init__(self,v,path=DEV,policy=None):
        self.path=Path(path)
        self.path.parent.mkdir(parents=True,exist_ok=True)
        self.engine=create_engine("sqlite:///"+self.path.as_posix())
        @event.listens_for(self.engine,"connect")
        def connect(conn,_):
            conn.execute("PRAGMA foreign_keys=ON")
            conn.execute("PRAGMA busy_timeout=5000")
        migrate(self.engine)
        self.policy=policy or Policy()
        self.catalog={x.video_id:(x.category,x.creator_id,int(x.duration_seconds)) for x in v.itertuples()}
        self.cache=OrderedDict()
        self.full_writes=False
        with self.engine.begin() as db:
            known=set(db.scalars(select(videos.c.vid)))
            rows=[dict(vid=k,category=c,creator=a,duration=d) for k,(c,a,d) in self.catalog.items() if k not in known]
            if rows: db.execute(videos.insert(),rows)
            if not db.scalar(select(versions.c.version).where(versions.c.version=="live-1")):
                db.execute(versions.insert().values(version="live-1",created=time.time()))

    def create(self,prefs=(),uid=None,experiment="local",variant="dynamic"):
        uid=valid(uid or "L"+token()[:12])
        if not set(prefs)<=set(c for c,_,_ in self.catalog.values()):
            raise ValueError("Unknown preferred category")
        with self.engine.begin() as db:
            db.execute(users.insert().values(uid=uid,preferences=sorted(set(prefs)),created=time.time()))
            db.execute(assign.insert().values(aid=token(),uid=uid,experiment=valid(experiment),variant=valid(variant)))
        return uid

    def list_users(self):
        with self.engine.connect() as db:
            return list(db.scalars(select(users.c.uid)))

    def list_sessions(self,uid):
        with self.engine.connect() as db:
            return [dict(r) for r in db.execute(select(sessions).where(sessions.c.uid==uid)
                        .order_by(sessions.c.started.desc())).mappings()]

    def start(self,uid,ts=None):
        sid=token()
        self.record(uid,sid,"session_start",ts=ts)
        return sid

    def _read(self,db,uid):
        prefs=db.scalar(select(users.c.preferences).where(users.c.uid==uid))
        if prefs is None: raise ValueError("Unknown local user")
        data=[dict(r) for r in db.execute(select(events).where(events.c.uid==uid)
              .order_by(events.c.ts,events.c.seq)).mappings()]
        for c,ts in db.execute(select(rules.c.creator,rules.c.ts).where(rules.c.uid==uid)):
            vid=next(k for k,v in self.catalog.items() if v[1]==c)
            data.append(dict(kind="hide",vid=vid,ts=ts,sid="retained"))
        return prefs,data

    def _revision(self,db,uid):
        return db.scalar(select(revisions.c.revision).where(revisions.c.uid==uid))

    def _hot(self,db,uid):
        rev=self._revision(db,uid)
        if uid in self.cache and self.cache[uid][0]==rev:
            self.cache.move_to_end(uid)
            return self.cache[uid][1]
        prefs,data=self._read(db,uid)
        acc=Accumulator(self.catalog,prefs)
        for row in sorted(data,key=lambda r:(r["ts"],r.get("seq",0))):
            acc.add(row)
        self._keep(uid,rev,acc)
        return acc

    def _keep(self,uid,rev,acc):
        if len(acc.times)>128 or len(acc.states)+len(acc.exposures)>20000:
            self.cache.pop(uid,None)
            return
        self.cache[uid]=(rev,acc)
        self.cache.move_to_end(uid)
        while len(self.cache)>16:
            self.cache.popitem(last=False)

    def _invalidate(self,db,uid):
        self.cache.pop(uid,None)
        db.execute(revisions.delete().where(revisions.c.uid==uid))
        rev=token()
        db.execute(revisions.insert().values(uid=uid,revision=rev))
        return rev

    def rebuild(self,uid):
        with self.engine.begin() as db:
            self._invalidate(db,uid)
            self._project(db,uid)
        return self.state(uid)

    def _project(self,db,uid):
        prefs,data=self._read(db,uid)
        sid=db.scalar(select(sessions.c.sid).where(sessions.c.uid==uid).order_by(sessions.c.started.desc()))
        state=reduce_events(data,self.catalog,time.time(),sid,prefs,self.policy)
        for table,rows in ((watch,state["watches"]),(votes,[state["votes"]]),(creators,[state["creators"]]),
                           (profiles,[{k:state[k] for k in ("dynamic","session","short","long")}])):
            db.execute(table.delete().where(table.c.uid==uid))
            if rows: db.execute(table.insert(),[dict(uid=uid,payload=r) for r in rows])

    def record(self,uid,sid,kind,vid=None,**kw):
        return self.batch(uid,sid,[dict(kind=kind,vid=vid,**kw)])[0]

    def batch(self,uid,sid,rows,ranking=None):
        valid(uid);valid(sid)
        changed=[]
        pending=[]
        with self.engine.begin() as db:
            experiment=db.scalar(select(assign.c.experiment).where(assign.c.uid==uid))
            if not experiment: raise ValueError("Unknown user")
            session=db.execute(select(sessions).where(sessions.c.sid==sid,sessions.c.uid==uid)).mappings().first()
            for raw in rows:
                r=dict(raw)
                kind=r.pop("kind",None)
                vid=r.pop("vid",None)
                ts=timestamp(r.pop("ts",None))
                eid=valid(r.pop("eid",token()))
                query=r.pop("query",None)
                seconds=r.pop("seconds",0)
                seek=r.pop("seek_to",None)
                position=r.pop("position",None)
                source=valid(r.pop("source","local"))
                version=valid(r.pop("version","live-1"))
                if r or kind not in TYPES or (kind in ("search","session_start","session_end"))!=(vid is None):
                    raise ValueError("Invalid event or fields")
                if vid is not None and vid not in self.catalog: raise ValueError("Unknown video")
                d=self.catalog[vid][2] if vid else 0
                if type(seconds) not in (int,float) or not 0<=seconds<=d or (seconds and kind not in ("progress","pause","skip","completion")):
                    raise ValueError("Invalid watch duration")
                if kind=="completion" and seconds<.9*d: raise ValueError("Completion requires >=90% watched")
                if kind=="seek":
                    if type(seek) not in (int,float) or not 0<=seek<=d: raise ValueError("Invalid seek")
                elif seek is not None: raise ValueError("Unexpected seek")
                if kind=="search":
                    if not isinstance(query,str) or not query.strip() or len(query)>300: raise ValueError("Invalid query")
                elif query is not None: raise ValueError("Unexpected query")
                if position is not None and (type(position)!=int or position<1): raise ValueError("Invalid position")
                if kind=="impression" and position is None: raise ValueError("Missing position")
                event_row=dict(eid=eid,uid=uid,sid=sid,kind=kind,vid=vid,ts=ts,query=query,seconds=seconds,
                               duration=d,position=position,source=source,version=version,experiment=experiment,seek_to=seek)
                existing=db.execute(select(events).where(events.c.eid==eid)).mappings().first()
                if existing:
                    if any(existing[k]!=value for k,value in event_row.items() if k!="ts" or "ts" in raw):
                        raise ValueError("Conflicting event ID")
                    changed.append(False)
                    continue
                if not db.scalar(select(versions.c.version).where(versions.c.version==version)):
                    raise ValueError("Unregistered version")
                if kind=="session_start":
                    if session or db.scalar(select(sessions.c.sid).where(sessions.c.sid==sid)):
                        raise ValueError("Existing session")
                    session=dict(uid=uid,sid=sid,started=ts,ended=None)
                    db.execute(sessions.insert().values(**session))
                if not session or ts<session["started"] or (session["ended"] is not None and ts>session["ended"]):
                    raise ValueError("Event outside this user's session")
                if kind=="session_end":
                    latest=db.scalar(select(func.max(events.c.ts)).where(events.c.sid==sid))
                    if session["ended"] is not None or ts<latest: raise ValueError("Invalid session end")
                    db.execute(sessions.update().where(sessions.c.sid==sid).values(ended=ts))
                    session=dict(session,ended=ts)
                db.execute(events.insert().values(**event_row))
                if kind=="search": db.execute(searches.insert().values(uid=uid,eid=eid,query=query))
                if kind=="impression":
                    db.execute(impressions.insert().values(uid=uid,eid=eid,vid=vid,position=position))
                changed.append(True)
                pending.append(event_row)
            if ranking is not None:
                db.execute(results.insert().values(rid=token(),uid=uid,sid=sid,ts=time.time(),ranking=ranking))
            if pending:
                rev=self._revision(db,uid)
                hot=self.cache.get(uid)
                acc=hot[1] if hot and hot[0]==rev else None
                revision=self._invalidate(db,uid)
                late=acc is not None and min(a["ts"] for a in pending)<acc.last
                if late or self.full_writes or any(a["kind"]=="session_end" for a in pending):
                    self._project(db,uid)
        if pending and acc is not None and not late:
            for row in sorted(pending,key=lambda a:a["ts"]):
                acc.add(row)
            self._keep(uid,revision,acc)
        return changed

    def state(self,uid,sid=None,now=None):
        stamp=timestamp(now)
        with self.engine.connect() as db:
            acc=self._hot(db,uid)
            if stamp<acc.last:
                prefs,data=self._read(db,uid)
                acc=Accumulator(self.catalog,prefs)
                for row in sorted(data,key=lambda r:(r["ts"],r.get("seq",0))):
                    if row["ts"]<=stamp: acc.add(row)
            if sid is not None and sid not in acc.times: raise ValueError("Unknown session")
            return acc.value(stamp,sid or acc.latest,self.policy)

    def get_session_interests(self,user_id): return self.state(user_id)["session"]
    def get_short_term_interests(self,user_id): return self.state(user_id)["short"]
    def get_long_term_interests(self,user_id): return self.state(user_id)["long"]
    def get_dynamic_user_profile(self,user_id): return self.state(user_id)["dynamic"]
    def detect_interest_shift(self,user_id): return self.state(user_id)["shift"]

    def show_feed(self,uid,sid,rows,source):
        self.batch(uid,sid,[dict(kind="impression",vid=r["video_id"],position=i+1,source=source)
                             for i,r in enumerate(rows)],ranking=rows)

    def feeds(self,uid):
        with self.engine.connect() as db:
            return list(db.scalars(select(results.c.ranking).where(results.c.uid==uid).order_by(results.c.ts.desc()).limit(2)))

    def export(self,uid,path):
        with self.engine.begin() as db:
            self._project(db,uid)
            payload={t.name:[dict(r) for r in db.execute(select(t).where(t.c.uid==uid)).mappings()]
                     for t in M.tables.values() if "uid" in t.c}
        with Path(path).open("x",encoding="utf8") as f: json.dump(payload,f,indent=2)

    def delete(self,uid,confirmation,days=None):
        if confirmation!=f"DELETE {uid}": raise ValueError("Confirmation mismatch")
        with self.engine.begin() as db:
            self._read(db,uid)
            if days is None:
                db.execute(users.delete().where(users.c.uid==uid))
            else:
                if type(days)!=int or days<1: raise ValueError("Positive retention days required")
                cutoff=time.time()-days*86400
                expired=select(sessions.c.sid).where(sessions.c.uid==uid,sessions.c.ended<cutoff)
                last={}
                for vid,kind,ts in db.execute(select(events.c.vid,events.c.kind,events.c.ts)
                        .where(events.c.sid.in_(expired),events.c.kind.in_(["hide","unhide"]))
                        .order_by(events.c.ts,events.c.seq)):
                    last[self.catalog[vid][1]]=(kind,ts)
                for c,(kind,ts) in last.items():
                    db.execute(rules.delete().where(rules.c.uid==uid,rules.c.creator==c))
                    if kind=="hide": db.execute(rules.insert().values(uid=uid,creator=c,ts=ts))
                db.execute(sessions.delete().where(sessions.c.uid==uid,sessions.c.ended<cutoff))
                self._invalidate(db,uid)
                self._project(db,uid)
        self.cache.pop(uid,None)
