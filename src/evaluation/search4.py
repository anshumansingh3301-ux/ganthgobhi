"""Topic tags define labels before retrieval. No partial matches for absent intents."""
import json,sys
from time import perf_counter
import numpy as np
import pandas as pd
from src.preprocessing.data import load
from src.recommendation.embeddings import OUT,Encoder,vectors
from src.recommendation.semantic import Keyword

JUDGMENTS=[
 ("English","Learn artificial intelligence","AI models"),
 ("Hindi","कृत्रिम बुद्धिमत्ता सीखें","AI models"),
 ("Hinglish","AI model banana seekho","AI models"),
 ("English","Improve communication skills","public speaking"),
 ("Hindi","मंच पर बोलने का अभ्यास","public speaking"),
 ("Hinglish","Stage par bolna kaise seekhe","public speaking"),
 ("English","Beginner fitness exercises","bodyweight exercises"),
 ("Hindi","बिना उपकरण की कसरत","bodyweight exercises"),
 ("Hinglish","Bina equipment ke bodyweight workout","bodyweight exercises"),
 ("English","Life on a university campus","college life"),
 ("Hindi","कॉलेज की ज़िंदगी","college life"),
 ("Hinglish","College ki masti","college life"),
 ("English","Planning a monthly budget","budgeting"),
 ("Hindi","महीने का बजट बनाना","budgeting"),
 ("Hinglish","Har mahine ka budget kaise banaye","budgeting"),
 ("English","How to earn money online",None),("Hinglish","Ghar baithe paise kaise kamaye",None),
 ("Hindi","बिना पैसे लगाए बिजनेस",None),("English","Funny gaming videos",None),
 ("English","Horror gameplay",None),("English","Budget travel in India",None)]


def run(key):
    from threadpoolctl import threadpool_limits
    import torch
    torch.set_num_threads(4)
    v,_=load()
    keyword=Keyword(v)
    topics=v.tags.str.split(",").str[1].str.strip()
    enc=Encoder(key)
    x,_=vectors(v,key,"full",enc)
    q=enc.encode([row[1] for row in JUDGMENTS])
    rows=[]
    with threadpool_limits(1):
        for i,(lang,text,topic) in enumerate(JUDGMENTS):
            labels=(topics==topic).to_numpy()
            if topic is not None:
                assert labels.sum()==50
            for model in (["tfidf",key] if key=="en" else [key]):
                start=perf_counter()
                s=keyword.scores(text) if model=="tfidf" else x@q[i]
                idx=np.argsort(-s,kind="stable")[:10] if np.any(s>0) else []
                ms=(perf_counter()-start)*1000
                rows.append(dict(language=lang,query=text,topic=topic,model=model,ms=ms,
                                 precision=float(labels[idx].sum()/10) if topic else None,
                                 hit=int(labels[idx].any()) if topic else None,
                                 top=[dict(id=v.video_id.iat[j],title=v.title.iat[j],score=float(s[j])) for j in idx[:3]]))
    (OUT/f"phase_4_search_{key}.json").write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding="utf8")
    pd.DataFrame(rows).drop(columns="top").to_csv(OUT/f"phase_4_search_{key}.csv",index=False)


if __name__=="__main__":
    run(sys.argv[1])
