import json
import pandas as pd
from src.evaluation.phase4 import build,START,LOCK,OUT,Six
from src.recommendation.embeddings import vectors
from src.recommendation.semantic import Semantic,Keyword


class SemanticConsole:
    def __init__(self,v,e):
        self.v,self.e=v,e
        self.lock=json.loads(LOCK.read_text())
        self.f=None
        self.searcher=None

    def search(self,key):
        if self.searcher is None or self.searcher.key!=key:
            self.searcher=None
            self.searcher=Semantic(self.v,self.e,vectors(self.v,key,"full")[0],key,START)
        return self.searcher

    def handle(self,choice,show):
        if choice=="30":
            frame=pd.read_csv(OUT/"phase_4_evaluation.csv")
            show(frame[["period","model","P10","R10","NDCG10","HR10","category_diversity","coverage"]])
            return
        if choice=="28":
            import torch
            print("CUDA",torch.cuda.is_available())
            if torch.cuda.is_available():
                print(torch.cuda.get_device_name(),"Free/total MiB",[round(z/2**20) for z in torch.cuda.mem_get_info()])
            for data in json.loads((OUT/"phase_4_summary.json").read_text())["devices"]:
                print("Recorded benchmark",data)
            return
        if choice in ("22","24","26"):
            q=input("Search (English / Hindi / Hinglish): ")
            s=self.search("en" if choice=="22" else "multi")
            if choice=="26":
                scores=Keyword(self.v).scores(q)
                if scores.max()>0:
                    print("TF-IDF")
                    show(s.table(scores,10))
                else:
                    print("No TF-IDF matches.")
            print("Semantic",s.key)
            show(s.semantic_search(q))
            return
        if self.f is None:
            self.f=build(self.v,self.e,START,self.lock)
        if choice=="25":
            show(self.f.sem.get_semantically_similar_videos(input("Video: ").strip().upper()))
            return
        uid=input("User [U0001] or NEW: ").strip().upper() or "U0001"
        if choice=="23":
            rec=self.f.sem.get_semantic_recommendations(uid)
            show(rec)
            print(json.dumps(self.f.sem.explain_semantic_recommendation(uid,rec.video_id.iat[0]),indent=2))
            return
        presets={"1 Maximum relevance":self.lock["winner"],"2 Balanced discovery":"balanced",
                 "3 High diversity":"high_diversity","4 New content discovery":"new_content",
                 "5 Semantic enhanced":self.lock["semantic_best"]}
        key=self.lock["semantic_best"]
        if choice=="29":
            print(*presets,sep="\n")
            num=input("Preset 1-5: ").strip()
            if num not in ("1","2","3","4","5"):
                raise ValueError("Choose 1 to 5")
            key=list(presets.values())[int(num)-1]
        if key in ("optimized","rrf"):
            from src.recommendation.hybrid import Settings
            from src.evaluation.phase4 import PREVIOUS
            self.f.h.config=Settings(**PREVIOUS[key])
            show(self.f.h.get_hybrid_recommendations(uid)[["video_id","title","score"]])
            return
        cfg=Six(**self.lock["configs"][key])
        rows=self.f.recommend(uid,cfg)
        print(key)
        show(pd.DataFrame(rows)[["video_id","title","category","score","adjustment"]])
        vid=input("Explain video [first]: ").strip().upper() or rows[0]["video_id"]
        print(json.dumps(self.f.explain(uid,vid,cfg),indent=2))
