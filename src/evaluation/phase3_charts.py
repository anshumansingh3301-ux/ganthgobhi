"""Generate benchmark figures and an isolated full-history feedback example."""
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from src.preprocessing.data import load
from src.recommendation.simulator import presets,changes
from src.recommendation.hybrid import Hybrid,OUT,KEYS

INK="#173455"
TEAL="#087f78"
GOLD="#d17a29"
COLORS=[INK,TEAL,GOLD,"#7755ac","#86b9cf"]


def figure(title,subtitle,cols=1):
    f,axes=plt.subplots(1,cols,figsize=(12,7),squeeze=False)
    f.subplots_adjust(left=.17,right=.91,bottom=.14,top=.77,wspace=.65)
    f.text(.045,.93,"GanthGobhi    /    PHASE 03    •    SYNTHETIC",color=TEAL,weight="bold")
    f.text(.045,.86,title,color=INK,size=19,weight="bold")
    f.text(.045,.81,subtitle,color="#465e73",size=11)
    for ax in axes[0]:
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0,pad=6)
    return f,axes[0]


def save(f,key):
    f.savefig(OUT/("phase_3_"+key+".png"),dpi=140)
    plt.close(f)


def main():
    d=pd.read_csv(OUT/"phase_3_evaluation.csv").iloc[:10].copy()
    d.index=["Popularity","TF-IDF","User KNN","Item KNN","ALS","Fixed","RRF","Adaptive","Optimized","Diverse"]
    f,(a,)=figure("Model comparison","Values per column. Darker teal indicates a larger value within that metric.")
    grid=d[["P5","P10","R5","R10","NDCG10","HR10","coverage","category_diversity","creator_diversity","novelty"]]
    vals=(grid-grid.min())/(grid.max()-grid.min())
    a.imshow(vals,cmap="GnBu",aspect="auto")
    a.set_xticks(range(10),["P@5","P@10","R@5","R@10","NDCG","Hit rate","Reach","Category","Creator","Bits"],rotation=25)
    a.set_yticks(range(10),d.index)
    for i,j in np.ndindex(grid.shape):
        a.text(j,i,f"{grid.iloc[i,j]:.4f}",ha="center",va="center",size=9,
               color="white" if vals.iloc[i,j]>.72 else INK)
    save(f,"comparison")
    for key,title,fields in [
        ("precision_recall","Top ten relevance",[("P10","Precision (%)"),("R10","Recall (%)")]),
        ("ndcg","Discounted ranking quality",[("NDCG10","NDCG@10")]),
        ("hit_rate","Users with at least one hit",[("HR10","Hit rate (%)")]),
        ("latency","Serial request latency",[("mean_ms","Mean (ms)"),("p95_ms","P95 (ms)")])]:
        f,axes=figure(title,"October–December 2025    /    1,000 users    /    Adaptive and Optimized share one configuration",len(fields))
        for ax,(col,label) in zip(axes,fields):
            vals=d[col]*(100 if "%" in label else 1)
            bars=ax.barh(d.index,vals,color=[INK]*5+[TEAL,GOLD,TEAL,TEAL,TEAL],height=.62)
            ax.set_xlim(0,vals.max()*1.32)
            ax.invert_yaxis()
            ax.bar_label(bars,fmt="%.4f" if col=="NDCG10" else "%.2f",padding=5)
            ax.set_xlabel(label)
        save(f,key)
    f,(a,)=figure("Category diversity versus ranking quality","Log-scale horizontal axis separates lists with very low category diversity.")
    for i,(label,r) in enumerate(d.iterrows()):
        if label=="Adaptive":
            continue
        a.scatter(r.category_diversity,r.NDCG10,color=TEAL if i>=5 else INK,s=65)
        a.annotate(label,(r.category_diversity,r.NDCG10),xytext=(5,{2:9,3:-10,4:-14,5:-16,8:10,9:-12}.get(i,5)),textcoords="offset points")
    a.set(xscale="log",xlabel="Fraction of pairs from different categories",ylabel="NDCG@10",ylim=(-.004,.09),xlim=(.0004,2))
    a.grid(alpha=.15)
    save(f,"diversity")
    v,e=load()
    h=Hybrid(v,e,presets()["Optimized Hybrid"])
    uid="U0001"
    before=h.get_hybrid_recommendations(uid)
    explanation=h.explain_hybrid_recommendation(uid,before.video_id.iloc[0])
    def affinity():
        idx,_,raw,_=h.candidates(uid,len(v))
        return pd.Series(raw[:,0]).groupby(h.categories[idx]).mean()
    pre=affinity()
    h.feedback(uid,before.video_id.iloc[0],"dislike",0)
    after=h.get_hybrid_recommendations(uid)
    prefs=pd.DataFrame({"Before":pre,"After":affinity()})
    prefs.to_csv(OUT/"phase_3_preferences.csv")
    change=changes(before,after)
    change.to_csv(OUT/"phase_3_feedback.csv",index=False)
    (OUT/"phase_3_feedback.json").write_text(json.dumps(dict(user=uid,action="dislike",explanation=explanation,
        before=before.to_dict("records"),after=after.to_dict("records")),indent=2))
    for key,title,df in [
        ("weights","Base versus effective model weights",pd.DataFrame([h.config.w,list(explanation["weights"].values())],
          columns=KEYS,index=["Base","U0001"])),
        ("contributions","Where the ranking score comes from",pd.DataFrame(before.contributions.tolist(),index=before.video_id))]:
        f,(a,)=figure(title,"Full history demo    /    U0001    /    Before feedback")
        df.plot.barh(stacked=True,ax=a,color=COLORS,width=.65)
        a.invert_yaxis()
        a.legend(ncols=5,loc="upper center",bbox_to_anchor=(.5,-.07),frameon=False)
        save(f,key)
    f,(a,)=figure("Content profile shift after a dislike","U0001    /    Mean cosine with available videos in each category, including negative scores")
    prefs.plot.barh(ax=a,color=[INK,TEAL],width=.75)
    a.legend(frameon=False)
    save(f,"preferences")
    f,(a,)=figure("One dislike changes the top ten","U0001    /    V2959 disliked    /    Left shows the original ranking. Right shows the refreshed ranking.")
    a.axis("off")
    a.set(xlim=(0,1),ylim=(10.5,.5))
    for j,frame in enumerate([before,after]):
        for rank,vid in enumerate(frame.video_id,1):
            a.text(.12 if not j else .78,rank,f"{rank:02}   {vid}",va="center",color=INK,weight="bold")
            if not j and vid in after.video_id.values:
                a.plot([.26,.75],[rank,int(after[after.video_id==vid]["rank"].iloc[0])],color=TEAL,lw=2)
            elif vid not in (before if j else after).video_id.values:
                a.text(.69 if j else .26,rank,"IN" if j else "OUT",color=GOLD,va="center")
    save(f,"feedback")


if __name__=="__main__":
    main()
