"""Phase 5 figures use only aggregate synthetic reports."""
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from src.preprocessing.data import ROOT

OUT=ROOT/"reports"
INK="#163355"
TEAL="#007e76"
GOLD="#cd6d29"
COLORS=[INK,TEAL,GOLD,"#7963ac"]


def page(title,detail):
    fig,ax=plt.subplots(figsize=(11.8,6.8))
    fig.subplots_adjust(left=.19,right=.93,top=.73,bottom=.15)
    fig.text(.055,.93,"GanthGobhi    /    PHASE 05    •    SYNTHETIC",color=TEAL,weight="bold")
    fig.text(.055,.85,title,fontsize=18,color=INK,weight="bold")
    fig.text(.055,.79,detail,color="#445b73",fontsize=10)
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0,pad=6)
    ax.set_axisbelow(True)
    return fig,ax


def save(fig,key):
    fig.savefig(OUT/f"phase_5_{key}.png",dpi=150)
    plt.close(fig)


def main():
    def table(key): return pd.read_csv(OUT/f"phase_5_{key}.csv")
    t=table("timeline")
    a=t[t["mode"]=="relevance"]
    d=table("evaluation")
    labels=["Phase 3 adaptive","Phase 3 RRF","Semantic hybrid","Session","Time decay","Dynamic","Balanced"]
    for key,title,cols,ylabel in [
        ("timeline","Interest weights during the switch",["gaming","technology"],"Signed affinity"),
        ("adaptation","The feed shifted after one positive step",["gaming_picks","technology_picks"],"Top-ten slots")]:
        f,ax=page(title,"Odd steps are technology completions with likes. Even steps are early gaming skips.")
        for col,color in zip(cols,[INK,TEAL]):
            ax.plot(a.step,a[col],marker="o",color=color,label=col.split("_")[0].title(),lw=2.5)
        ax.axvline(3,color=GOLD,ls="--",label="Confirmed change")
        ax.set(xlabel="Scripted step",ylabel=ylabel,xticks=range(11))
        ax.legend(ncols=3,frameon=False,loc="center right")
        ax.grid(axis="y",alpha=.2)
        save(f,key)
    f,ax=page("Category preferences before and after","Signed weights can be negative after repeated early skips.")
    b=a.iloc[[0,-1]][["gaming","technology"]].copy()
    b.index=["Before","After"]
    b.T.rename(index=str.title).plot.barh(ax=ax,color=[INK,TEAL])
    ax.axvline(0,color="#b0bac6")
    ax.legend(frameon=False)
    save(f,"preferences")
    drift=table("drift")
    f,ax=page("Adaptation with established gaming histories","20 users. Each odd step is a technology completion and like. Even steps are early gaming skips.")
    for i,(name,g) in enumerate(drift.groupby("model")):
        ax.plot(g.step,g.tech,label=name,linewidth=2,linestyle="--" if i%2 else "-")
    ax.set(xlabel="Scripted step",ylabel="Mean technology picks out of ten",xticks=range(11))
    ax.legend(ncols=2,frameon=False,loc="center right")
    save(f,"established")
    w=table("watches")
    f,ax=page("Viewing time per session–video pair","Fifteen scripted observations. Pauses and seeks do not add playback time.")
    ax.hist(w.seconds,bins=[0,10,60,300,600,900,1200,1500,1800],color=TEAL,edgecolor="white")
    ax.set(xlabel="Seconds watched",ylabel="Video observations")
    save(f,"watch")
    f,ax=page("Viewing activity by session","The second session combines technology completions with short gaming skips.")
    w.groupby("sid")[["completed","skipped"]].sum().rename(columns=str.title).plot.barh(ax=ax,color=[TEAL,GOLD])
    ax.set(xlabel="Video count",ylabel="Session")
    ax.legend(frameon=False)
    save(f,"sessions")
    f,ax=page("First five recommendations","Relevance mode   /   Synthetic gaming-to-technology experiment")
    ax.axis("off")
    feeds=json.loads((OUT/"phase_5_feeds.json").read_text())
    for i,k in enumerate(["before","after"]):
        x=-.12+i*.60
        ax.text(x,.92,k.upper()+"     /     "+feeds[k]["relevance"][0]["category"],transform=ax.transAxes,color=[INK,TEAL][i],weight="bold")
        for j,r in enumerate(feeds[k]["relevance"][:5]):
            ax.text(x,.76-j*.16,r["video_id"]+"   "+r["title"].split(" - ")[0],transform=ax.transAxes,size=10)
    save(f,"feeds")
    g=table("cold")
    f,ax=page("Ranking with limited viewing history","100 masked users. One list per user against all relevant future items. No onboarding hints.")
    ax.plot(g.history.astype(str),100*g.hit10,marker="o",lw=3,color=TEAL)
    ax.set(xlabel="Interactions available (discrete groups)",ylabel="Hit rate @10 (%)",ylim=(0,22))
    ax.grid(axis="y",alpha=.2)
    save(f,"cold")
    f,ax=page("Next-positive ranking quality","745 positive targets   /   100 users   /   Higher NDCG rewards earlier hits")
    bars=ax.barh(labels,d.ndcg10,color=[INK]*3+[TEAL]*3+[GOLD],height=.6)
    ax.bar_label(bars,fmt="%.4f",padding=4)
    ax.set(xlabel="NDCG@10",xlim=(0,.05))
    ax.invert_yaxis()
    save(f,"comparison")
    f,ax=page("Category variety versus relevance","Each point represents one policy. Labels identify models in the same region.")
    for i,r in d.iterrows():
        ax.scatter(100*r.category_diversity,r.ndcg10,s=70,color=INK if i<3 else TEAL)
        ax.annotate(labels[i],(100*r.category_diversity,r.ndcg10),xytext=[(-27,-21),(6,5),(6,0),(4,12),(28,1),(0,-27),(-52,9)][i],textcoords="offset points",size=9)
    ax.set(xlabel="Different-category pairs (%)",ylabel="NDCG@10",ylim=(.014,.045),xscale="symlog",xlim=(-.5,32))
    ax.grid(alpha=.15)
    save(f,"diversity")
    times=table("latency")
    f,ax=page("Time to persist and project each event","25 SQLite actions in the isolated simulation. Excludes model inference and session boundaries.")
    ax.bar(range(1,len(times)+1),times.ms,color=TEAL)
    ax.axhline(times.ms.quantile(.95),label="P95",color=GOLD,ls="--")
    ax.set(xlabel="Action sequence",ylabel="Milliseconds")
    ax.legend(frameon=False)
    save(f,"latency")


if __name__=="__main__":
    main()
