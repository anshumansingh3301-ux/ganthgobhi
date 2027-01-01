import json
import pandas as pd
from src.preprocessing.data import ROOT
from src.evaluation.phase2 import OUT, fit
from src.recommendation.collaborative import Collaborative


def demo(v, e):
    configs = json.loads((OUT/"phase_2_summary.json").read_text())["configs"]
    return {mode: fit(mode,v,e,options) for mode, options in configs.items()}


def handle(choice, models, show):
    if choice == "16":
        print("October holdout | stored benchmark | rates in fractions")
        results = pd.read_csv(OUT/"phase_2_evaluation.csv").set_index("model")
        print(results.T.round(6).to_string())
        return
    if choice == "18":
        x = models["als"].raw
        print(f"Full history | {x.shape[0]} users x {x.shape[1]} videos | {x.nnz} observed")
        print(f"Sparsity {1-x.nnz/(x.shape[0]*x.shape[1]):.4%} | positive {(x.data>0).sum()} | negative {(x.data<0).sum()}")
        return
    if choice == "12":
        table = models["item"].get_similar_items(input("Video ID: ").strip().upper())
    else:
        uid = input("User ID (U0001 or NEW): ").strip().upper()
        if choice == "11":
            table = models["user"].get_similar_users(uid)
        elif choice == "17":
            mode = input("Model (user/item/als): ").strip().lower()
            if mode not in models:
                raise ValueError("Choose user, item or als")
            print(models[mode].explain(mode, uid, input("Video ID: ").strip().upper()))
            return
        else:
            mode = {"13":"user","14":"item","15":"als"}[choice]
            table = models[mode].recommend(mode, uid, 10)
    if table.empty:
        print("No eligible neighbours or unseen videos.")
    else:
        show(table)
