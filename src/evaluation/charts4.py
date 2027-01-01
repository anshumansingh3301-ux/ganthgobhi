import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from sklearn.decomposition import PCA
from threadpoolctl import threadpool_limits
from src.evaluation.phase4 import OUT,load,build,START,LOCK,Six
from src.recommendation.neural_fusion import SIGNALS

INK="#17385b"
TEAL="#00877c"
GOLD="#d57832"
colors=[INK,TEAL,GOLD,"#9a65b9","#648eba","#8c5d46"]
labels=["TF-IDF","Item KNN","Phase 3 adaptive","Phase 3 RRF","Semantic","Six weighted","Six adaptive","Six RRF","Initial","Balanced","High diversity","New content"]


def canvas(title,sub):
    f,a=plt.subplots(figsize=(12,7.4))
    f.subplots_adjust(left=.19,right=.94,top=.76,bottom=.14)
    f.text(.055,.93,"GanthGobhi    /    SEMANTIC RETRIEVAL    +    04",color=TEAL,weight="bold")
    f.text(.055,.86,title,color=INK,weight="bold",size=18)
    f.text(.055,.81,sub,color="#445b72",size=11)
    a.spines[:].set_visible(False)
    a.tick_params(length=0,pad=6)
    return f,a


def finish(f,key):
    f.savefig(OUT/("phase_4_"+key+".png"),dpi=145)
    plt.close(f)


def bars(df,key,title,sub,unit):
    f,a=canvas(title,sub)
    df.plot.barh(ax=a,color=colors,width=.75)
    a.invert_yaxis()
    a.set_xlabel(unit)
    a.legend(loc="lower center",bbox_to_anchor=(.5,1),ncols=4,frameon=False)
    a.set_ylabel("")
    a.xaxis.grid(alpha=.15)
    a.set_axisbelow(True)
    finish(f,key)


def main():
    summary=json.loads((OUT/"phase_4_summary.json").read_text())
    lock=summary["selection"]
    df=pd.DataFrame(summary["results"])
    d=df[df.period=="fresh"].copy()
    d.index=labels
    bars(pd.DataFrame({"Historical":df[df.period=="historical"].NDCG10.to_numpy(),"Fresh":d.NDCG10}),
         "performance","Ranking quality across two test periods","Historical results were previously inspected. Fresh results use a new synthetic seed.","NDCG@10")
    bars(d[["mean_ms","p95_ms"]],"latency","Per-user recommendation latency","Fresh continuation   /   serial ranking with embeddings resident","Milliseconds")
    search=pd.concat([pd.read_csv(OUT/f"phase_4_search_{k}.csv") for k in ("en","multi")]).drop_duplicates(["model","query"])
    search.to_csv(OUT/"phase_4_search.csv",index=False)
    bars(search.groupby(["language","model"]).precision.mean().unstack()*100,"search","Retrieval by language","Five queries per language. Exact topic proxies define relevance. Unlabelled intents excluded.","Precision@10 (%)")
    stats=pd.DataFrame(summary["devices"]).set_index("key")
    cols=[k for k in ["cpu_128_s","cuda_128_s"] if k in stats.columns]
    bars(stats[cols],"gpu","Encoder inference time","128 identical full metadata strings per device, after warmup","Seconds")
    bars(stats[["peak_process_MiB","peak_cuda_MiB"]],"memory","Encoder memory peaks","Process working set and PyTorch GPU allocation use different counters.","MiB")
    speed=pd.DataFrame({k:[r[k]["encoded"]/r[k]["seconds"] for r in summary["devices"]] for k in ["full","short"]},index=stats.index)
    bars(speed,"speed","Embedding throughput","Includes cache serialization. Full uses all fields. Short uses title and tags.","Videos per second")
    f,a=canvas("Relevance versus semantic variety","Fresh continuation   /   numbers identify models in the legend")
    for i,(name,r) in enumerate(d.iterrows()):
        a.scatter(r.semantic_diversity,r.NDCG10,s=120,label=f"{i+1}   {name}",color=colors[i%6],marker="o" if i<6 else "s")
        a.annotate(str(i+1),(r.semantic_diversity,r.NDCG10),xytext=(4,7 if i%2 else -14),textcoords="offset points")
    a.set_xlabel("Mean pairwise cosine distance")
    a.set_ylabel("NDCG@10")
    a.legend(loc="center left",bbox_to_anchor=(1, .5),frameon=False)
    f.subplots_adjust(right=.74)
    a.grid(alpha=.15)
    finish(f,"diversity")
    v,e=load()
    nf=build(v,e,START,lock)
    x=nf.sem.x
    f,a=canvas("Video similarity by topic","Two videos per category. Row and column labels mark the centre of each pair.")
    idx=[500*i+j for i in range(10) for j in (0,1)]
    image=a.imshow(x[idx]@x[idx].T,cmap="viridis",vmin=-.1,vmax=1)
    a.set_xticks(np.arange(.5,20,2),v.category.unique(),rotation=40,ha="right",fontsize=8)
    a.set_yticks(np.arange(.5,20,2),v.category.unique())
    f.colorbar(image,ax=a)
    f.subplots_adjust(bottom=.19)
    finish(f,"heatmap")
    pca=PCA(n_components=2,random_state=7445)
    coords=pca.fit_transform(x)
    pd.DataFrame(dict(id=v.video_id,category=v.category,pc1=coords[:,0],pc2=coords[:,1])).to_csv(OUT/"phase_4_pca.csv",index=False)
    f,a=canvas("Catalogue in two principal components",f"5,000 synthetic videos   /   {100*pca.explained_variance_ratio_.sum():.1f}% of variance retained. Colours show known labels.")
    for cat in v.category.unique():
        a.scatter(*coords[v.category==cat].T,s=8,alpha=.55,label=cat)
    a.legend(loc="center left",bbox_to_anchor=(1,.5),frameon=False)
    f.subplots_adjust(right=.77)
    a.set(xlabel="PC 1",ylabel="PC 2")
    finish(f,"pca")
    cfg=Six(**lock["configs"][lock["semantic_best"]])
    rows=nf.recommend("U0001",cfg)
    details=[nf.explain("U0001",r["video_id"],cfg) for r in rows]
    (OUT/"phase_4_sample.json").write_text(json.dumps(details,indent=2))
    f,a=canvas("Six-signal contribution breakdown","U0001   /   full 2025 history   /   score components before any discovery adjustment")
    pd.DataFrame([r["contributions"] for r in rows],index=[r["video_id"] for r in rows]).plot.barh(stacked=True,ax=a,color=colors)
    a.invert_yaxis()
    a.legend(ncols=6,loc="lower center",bbox_to_anchor=(.5,1),frameon=False)
    finish(f,"contributions")


if __name__=="__main__":
    with threadpool_limits(1):
        main()
