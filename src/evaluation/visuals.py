import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from src.preprocessing.data import ROOT, load
from src.evaluation.phase2 import OUT
from src.recommendation.console import demo

COLORS = ["#7c899d","#27509c","#20918b","#d37e31","#7556a9"]
LABELS = ["Popular","TF-IDF","User KNN","Item KNN","ALS"]


def figure(title, panels=1, full=False):
    fig, axes = plt.subplots(1,panels,figsize=(11,6.3),squeeze=False)
    fig.subplots_adjust(left=.14,right=.94,top=.77,bottom=.17,wspace=.58)
    fig.text(.055,.92,"GanthGobhi    /    SYNTHETIC   +   "+("FULL HISTORY" if full else "OCT–DEC 2025 HOLDOUT"),
             color="#147e78",weight="bold")
    fig.text(.055,.84,title,fontsize=18,color="#142d43",weight="bold")
    return fig, axes[0]


def save(fig, key):
    fig.savefig(OUT/("phase_2_"+key+".png"),dpi=150)
    plt.close(fig)


def main():
    sns.set_theme(style="white",font_scale=.9)
    df = pd.read_csv(OUT/"phase_2_evaluation.csv")
    for name,title,fields in [
        ("performance","Ranking quality and reach",[("NDCG10","NDCG@10"),("HR10","Hit rate @10 (%)")]),
        ("precision_recall","Relevant videos in the first ten results",[("P10","Precision@10 (%)"),("R10","Recall@10 (%)")]),
        ("coverage","Share of catalogue recommended at least once",[("coverage","Catalogue coverage (%)")]),
        ("timing","Fit time and mean request latency",[("train_s","Fit (seconds)"),("latency_ms","Per user (ms)")])]:
        fig,axes = figure(title,len(fields))
        for ax,(field,label) in zip(axes,fields):
            s = df[field]*(100 if "%" in label else 1)
            bars = ax.barh(LABELS,s,color=COLORS,height=.57)
            ax.bar_label(bars,fmt="%.2f" if "%" in label else "%.4f",padding=4)
            ax.set_xlim(0,s.max()*1.4)
            ax.invert_yaxis()
            ax.set_title(label)
            sns.despine(ax=ax,left=True)
        save(fig,name)
    v,e=load()
    models=demo(v,e)
    models["als"].save(ROOT/"models/phase2_als.joblib")
    for mode in ("user","item"):
        m = models[mode]
        ids = m.users if mode=="user" else m.ids
        neighbors = m.similar(mode,0,11).iloc[:,0]
        idx = [0]+ids.get_indexer(neighbors).tolist()
        mat = m.graphs[mode][idx][:,idx].toarray()
        fig,axes = figure(mode.title()+" KNN   /   retained similarities around "+ids[0],full=True)
        sns.heatmap(mat,xticklabels=ids[idx],yticklabels=ids[idx],cmap="GnBu",
                    mask=np.eye(len(idx),dtype=bool),ax=axes[0],cbar_kws={"label":"Shrunk cosine"})
        axes[0].tick_params(axis="x",rotation=40)
        save(fig,mode+"_heatmap")
    x = models["als"].raw
    fig,axes=figure("Interaction frequency and signed feedback",2,True)
    for ax,data,label,color in zip(axes,[np.diff(x.tocsc().indptr),x.data],
                                    ["Views per video","Default interaction score"],COLORS[1:3]):
        ax.hist(data,bins=24,color=color)
        ax.set_xlabel(label)
        ax.set_ylabel("Videos" if label.startswith("Views") else "Events")
    save(fig,"distribution")
    fig,axes=figure("Observed user–video pairs   /   99% missing",full=True)
    axes[0].spy(x,markersize=.55,aspect="auto",color="#175c80")
    axes[0].xaxis.tick_bottom()
    axes[0].set(xlabel="Video index",ylabel="User index")
    save(fig,"sparsity")


if __name__ == "__main__":
    main()
