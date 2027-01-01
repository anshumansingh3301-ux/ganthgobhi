"""GanthGobhi-only terminal. No background collection."""
import json,re
import pandas as pd
from src.behaviour.store import Store,LOCAL,token
from src.behaviour.ranker import Ranker,selected
from src.preprocessing.data import ROOT


def reset_experiment(name,confirmation):
    folder=(LOCAL/"experiments").resolve()
    if not re.fullmatch("[a-f0-9]{32}",name) or confirmation!="RESET "+name:
        raise ValueError("Missing exact experiment confirmation")
    path=folder/(name+".sqlite")
    if path.is_symlink() or path.resolve().parent!=folder or not path.is_file():
        raise ValueError("Unknown experiment")
    path.unlink()


class Console:
    def __init__(self,v,e):
        self.v,self.e=v,e
        self.db=Store(v,policy=selected())
        self.uid=self.sid=self._r=None

    def ranker(self):
        if self._r is None:
            self._r=Ranker(self.v,self.e)
        return self._r

    def active(self):
        if not self.uid: raise ValueError("Select a local user with 31 or 32")
        if not self.sid: raise ValueError("Start or resume a session with 32")

    def feed(self,show,balanced=False):
        self.active()
        rows=self.ranker().feed(self.db,self.uid,self.sid,balanced)
        if not rows:
            print("No eligible videos")
            return
        self.db.show_feed(self.uid,self.sid,rows,"balanced" if balanced else "relevance")
        show(pd.DataFrame(rows)[["video_id","category","creator","title","score"]])
        print(rows[0]["reason"])

    def handle(self,c,show):
        if c=="31":
            print(", ".join(self.v.category.unique()))
            prefs=[p.strip() for p in input("Optional categories separated by commas: ").split(",") if p.strip()]
            self.uid=self.db.create(prefs)
            self.sid=None
            print("Local user",self.uid,"| choose 32 to start")
        elif c=="32":
            print("Users",self.db.list_users())
            uid=input("User ID [current]: ").strip() or self.uid
            if uid not in self.db.list_users(): raise ValueError("Unknown local user")
            sessions=self.db.list_sessions(uid)
            for i,s in enumerate(sessions):
                print(i+1,s["sid"],pd.Timestamp(s["started"],unit="s",tz="UTC"),"closed" if s["ended"] else "open")
            action=input("Session number, end NUMBER, or Enter for new: ").strip()
            if action:
                i=int(action.split()[-1])-1
                if not 0<=i<len(sessions): raise ValueError("Invalid session")
                s=sessions[i]
                if s["ended"]: raise ValueError("Closed session. Start a new one.")
                if action.startswith("end "):
                    self.db.record(uid,s["sid"],"session_end")
                    if self.sid==s["sid"]: self.sid=None
                    print("Closed")
                    return
                self.sid=s["sid"]
            else: self.sid=self.db.start(uid)
            self.uid=uid
            print("Active",uid,self.sid)
        elif c in ("33","34"):
            self.active()
            vid=input("Video ID: ").strip().upper()
            if vid not in self.db.catalog: raise ValueError("Unknown video")
            duration=self.db.catalog[vid][2]
            actions=("play pause resume progress seek completion replay skip click" if c=="33" else
                     "like unlike dislike share save follow unfollow hide unhide not_interested")
            print("Duration",duration,"seconds |",actions)
            kind=input("Action: ").strip()
            if kind not in actions.split(): raise ValueError("Invalid action")
            kwargs={}
            if kind in ("progress","completion","skip","pause"):
                kwargs["seconds"]=float(input("Cumulative actual seconds watched, excluding seek jumps: "))
            if kind=="seek": kwargs["seek_to"]=float(input("Target second: "))
            self.db.record(self.uid,self.sid,kind,vid,**kwargs)
            self.feed(show)
        elif c=="35":
            self.active()
            from src.recommendation.semantic import Keyword
            q=input("Local keyword query (stored in this profile): ").strip()
            self.db.record(self.uid,self.sid,"search",query=q)
            scores=Keyword(self.v).scores(q)
            state=self.db.state(self.uid,self.sid)
            hidden={a for a,b in state["creators"].items() if b.get("hidden")}
            rows=self.v.assign(score=scores)
            rows=rows[(rows.score>0)&~rows.creator_id.isin(hidden)&~rows.video_id.isin(state["blocked"])].nlargest(10,"score")
            if rows.empty:
                print("No eligible keyword matches")
                return
            entries=rows[["video_id","title","score"]].to_dict("records")
            self.db.show_feed(self.uid,self.sid,entries,"search")
            show(pd.DataFrame(entries))
            vid=input("Click video ID or Enter to skip: ").strip().upper()
            if vid:
                if vid not in rows.video_id.values: raise ValueError("Choose a shown video")
                self.db.record(self.uid,self.sid,"click",vid,position=list(rows.video_id).index(vid)+1,source="search")
                self.feed(show)
        elif c in ("36","37","38","39","42"):
            if not self.uid: raise ValueError("Select a local user")
            state=self.db.state(self.uid,self.sid)
            keys={"36":["session","dynamic","creator"],"37":["short"],"38":["long"],"39":["shift","session","long"],"42":["analytics"]}
            print(json.dumps({k:state[k] for k in keys[c]},indent=2))
            if c=="42":
                action=input("export / prune / delete / Enter: ").strip()
                if action=="export":
                    path=LOCAL/(token()+".json")
                    self.db.export(self.uid,path)
                    print("Private export",path)
                if action in ("prune","delete"):
                    days=int(input("Keep closed sessions for days: ")) if action=="prune" else None
                    self.db.delete(self.uid,input(f"Confirm {action} by typing DELETE {self.uid}: "),days)
                    if days is None: self.uid=self.sid=None
                    print("Completed")
        elif c=="40":
            self.feed(show,input("balanced or Enter for relevance: ").strip()=="balanced")
        elif c=="41":
            if not self.uid: raise ValueError("Choose 32 first")
            feeds=self.db.feeds(self.uid)
            if len(feeds)<2: raise ValueError("Show two feeds first")
            show(pd.DataFrame({"before":pd.Series([r["video_id"] for r in feeds[1]]),
                               "after":pd.Series([r["video_id"] for r in feeds[0]])}))
            print(feeds[0][0].get("reason","Search result"))
        elif c=="43":
            from src.behaviour.demo import experiment
            result=experiment(self.ranker())
            for key in ("before","after"):
                print(key)
                show(pd.DataFrame(result[key]["relevance"])[["video_id","category","title"]])
            print("Recent technology completions and likes increase affinity. Early gaming skips reduce it.")
        elif c=="44":
            print([x.stem for x in (LOCAL/"experiments").glob("*.sqlite")])
            name=input("Selected experiment ID: ").strip()
            reset_experiment(name,input(f"Type RESET {name}: "))
            print("Selected isolated experiment removed. Aggregate reports retained.")
        elif c=="45":
            from src.evaluation.phase5 import run
            from threadpoolctl import threadpool_limits
            from src.evaluation.charts5 import main as charts
            with threadpool_limits(1):
                run()
                charts()
            self._r=None
            self.db.policy=selected()
