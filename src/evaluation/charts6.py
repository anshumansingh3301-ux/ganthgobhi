"""Generate figures and consolidate Phase 6 evidence."""
import json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from src.evaluation.controls6 import read,OUT


def run():
    blue,green,red="#3055a6","#008371","#c65b30"
    plt.rcParams.update({"axes.spines.top":False,"axes.spines.right":False,
        "axes.edgecolor":"#aebdce","text.color":"#142746","axes.labelcolor":"#142746",
        "axes.prop_cycle":plt.cycler(color=[blue,green,red,"#884597","#af8129","#497f9b","#842653"])})
    def chart(key,title,sub,df,xlabel="",ylabel="",kind="bar",log=False):
        fig,ax=plt.subplots(figsize=(10.8,5.8))
        fig.text(.09,.93,title,fontsize=18,weight="bold")
        fig.text(.09,.87,sub,fontsize=11,color="#486080")
        if kind=="scatter":
            for name,row in df.iterrows():
                ax.scatter(row.category_diversity,row.NDCG10,s=65,label=name)
            ax.margins(.13)
        else:
            df.plot(kind=kind,ax=ax,rot=24 if kind=="bar" else 0,legend=False,
                    **({"marker":"o"} if kind=="line" else {}))
        if log:ax.set_yscale("log")
        if len(df.columns)>1:ax.legend(loc="upper left",bbox_to_anchor=(1.01,1),frameon=False)
        ax.set(xlabel=xlabel,ylabel=ylabel)
        ax.set_axisbelow(True)
        ax.grid(axis="y",alpha=.18)
        fig.tight_layout(rect=(.035,.02,.99,.84))
        fig.savefig(OUT/f"phase_6_{key}.png",dpi=160)
        plt.close(fig)
    df=read("evaluation").set_index("model")
    chart("ranking","Learned ordering leads on average","400 synthetic users   /   April to June   /   overlapping uncertainty",df[["NDCG10"]],ylabel="NDCG @ 10")
    chart("features","Topic affinity carries the largest gain","LightGBM   /   top ten features by total split gain",read("importance").head(10).set_index("feature").iloc[::-1],xlabel="Split gain",kind="barh")
    drift=read("drift")
    for k,title,val in [("drift","Short and long interests diverge","js"),("timeline","How quickly does the top ten change?","top10_share")]:
        chart(k,title,"Seven scripted sequences   /   mixed and temporary track Technology",drift.pivot(index="step",columns="scenario",values=val),"Interactions",val.replace("_"," "),"line")
    chart("tradeoff","Discovery increases variety at a cost","Each point represents one frozen ranking policy",df[["category_diversity","NDCG10"]],"Share of cross-category pairs","NDCG @ 10","scatter")
    chart("recall","A larger pool retrieves more positives","Round-robin retrieval   /   validation selected 200 candidates",read("candidates").set_index("pool"),"Pool size","Mean candidate recall","line")
    b=read("bandits").groupby("policy").mean().drop(columns="trial")
    b.to_csv(OUT/"phase_6_simulation.csv")
    chart("exploration","Thompson sampling in a changing simulator","40 synthetic runs   /   400 rounds each   /   separate from historical evaluation",b[["reward","regret"]],ylabel="Reward units")
    chart("cold","Limited history constrains ranking","100 separate synthetic users   /   truncated history   /   learned scores",read("cold").set_index("history")[["HR10","candidate_recall"]],"Retained events","Rate","line")
    lat=read("user_metrics").pivot(index="user",columns="model",values="ms")
    chart("latency","Warm request latency distribution","Shared retrieval timing included   /   model construction excluded",lat.quantile([.05,.25,.5,.75,.9,.95,.99]),"Quantile","Milliseconds","line")
    db=read("database").pivot(index="history",columns="write",values="mean_ms")
    chart("scaling","History replay dominates large writes","Temporary SQLite   /   ten timed click writes per cell   /   log scale",db,"Seed events","Mean milliseconds","line",True)
    chart("optimization","Incremental writes avoid most replay work","Full projection time divided by incremental write time",(db.rebuild/db.incremental).to_frame("speedup"),"Seed events","Speedup factor")
    p=OUT/"phase_6_summary.json"
    summary=json.loads(p.read_text())
    for key in ["candidates","database","drift","simulation","controls","vs_optimized","intervals","explanation"]:
        summary[key]=json.loads((OUT/"phase_6_explanation.json").read_text()) if key=="explanation" else json.loads(read(key).to_json(orient="records"))
    p.write_text(json.dumps(summary,indent=2))


if __name__=="__main__":run()
