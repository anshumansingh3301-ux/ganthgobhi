"""In-memory experiments. Only an explicit export writes session state."""
from dataclasses import replace, asdict
from datetime import datetime
import json
import pandas as pd
from src.recommendation.hybrid import Hybrid,Settings,CONFIG,KEYS,DEFAULT,valid_weights,OUT


def presets():
    return {"Balanced":Settings(), "Content-focused":Settings(w=(.75,.1,.07,.05,.03)),
            "Collaborative-focused":Settings(w=(.12,.38,.30,.18,.02)),
            "Discovery-focused":Settings(diversity=.4,exploration=.45,pool=100),
            "Popularity-focused":Settings(w=(.08,.05,.04,.03,.8)),
            "Optimized Hybrid":Settings(**json.loads(CONFIG.read_text())["optimized"])}


def changes(before,after):
    old = dict(zip(before.video_id,before["rank"]))
    new = dict(zip(after.video_id,after["rank"]))
    return pd.DataFrame([dict(video_id=vid,previous=old.get(vid,"new"),current=new.get(vid,"out"))
                         for vid in dict.fromkeys([*new,*old])])


def brief(frame):
    print(frame[["rank","video_id","title","score","original_rank"]].round(5).to_string(index=False))


def simulator(v,e,live=False):
    options = presets()
    h = Hybrid(v,e,options["Optimized Hybrid"])
    uid = input("User ID [U0001] or NEW: ").strip().upper() or "U0001"
    h.cb.user(uid)
    if uid=="NEW":
        print(", ".join(sorted(set(h.categories))))
        pref = input("Optional preferred category (exact spelling): ").strip()
        if pref:
            h.preferences[uid] = pref
    current = h.get_hybrid_recommendations(uid)
    previous = current
    previous_config = h.config
    actions = []
    brief(current)
    while True:
        try:
            if live:
                print("watch / like / dislike / skip / hide (not interested) / percent / explain / export / exit")
                print("Content and exclusions update now. KNN, ALS and global popularity stay fixed.")
            else:
                print("weights / toggle / preset / diversity / exploration / strategy / reset / show / compare / explain / export / exit")
                print(h.config.strategy,dict(zip(KEYS,valid_weights(h.config.w).round(4).tolist())),
                      "MMR",h.config.diversity,"exploration",h.config.exploration)
            action = input("> ").lower().strip()
            if action=="exit":
                return
            if action=="explain":
                print(json.dumps(h.explain_hybrid_recommendation(uid,input("Video: ").strip().upper()),indent=2))
                continue
            if action=="export":
                path = OUT/("experiment_"+datetime.now().strftime("%Y%m%d_%H%M%S_%f")+".json")
                path.write_text(json.dumps(dict(user=uid,actions=actions,previous_config=asdict(previous_config),
                    config=asdict(h.config),preferences=h.preferences,
                    session_weights={h.ids[i]:v for i,v in h.sessions.get(uid,{}).items()},
                    previous=previous.to_dict("records"),current=current.to_dict("records")),indent=2))
                print("Saved",path.name)
                continue
            old = h.config
            if live:
                vid = input("Video ID: ").strip().upper()
                if vid not in current.video_id.values and h.cb.video(vid) not in h.sessions.get(uid,{}):
                    raise ValueError("Choose a current or previously rated session video.")
                pct = float(input("Watched % [100]: ") or 100) if action in ("watch","like","percent") else 0
                h.feedback(uid,vid,action,pct)
                actions.append(dict(video_id=vid,action=action,watch_pct=pct))
            elif action=="weights":
                h.update_model_weights([float(x) for x in input("content item user als popularity: ").split()])
            elif action=="toggle":
                k = KEYS.index(input("Model: ").strip().lower())
                values = list(h.config.w)
                values[k] = 0 if values[k] else DEFAULT[k]
                h.update_model_weights(values)
            elif action=="preset":
                print(list(options))
                h.config = options[input("Exact preset name: ").strip()]
            elif action in ("diversity","exploration"):
                h.config = replace(h.config,**{action:float(input("0-1: "))})
            elif action=="strategy":
                h.config = replace(h.config,strategy=input("weighted/rrf/adaptive: ").strip())
            elif action=="reset":
                h.config = Settings()
            elif action=="compare":
                print(h.compare_recommendation_models(uid).to_string(index=False))
                continue
            elif action=="show":
                brief(current)
                continue
            else:
                print("Unknown command")
                continue
            previous,previous_config = current,old
            current = h.get_hybrid_recommendations(uid)
            brief(current)
            print(changes(previous,current).to_string(index=False))
        except (ValueError,KeyError) as exc:
            print("Check input:",exc)
