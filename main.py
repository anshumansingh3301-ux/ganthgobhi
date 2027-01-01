"""Local interactive demo with synthetic data."""
import os
os.environ["HF_HUB_DISABLE_TELEMETRY"]="1"
from src.preprocessing.data import load
from src.recommendation.engine import Engine
from src.evaluation.metrics import evaluate

MENU = """
GanthGobhi  |  Synthetic demo
 1  View available users          6  Find similar videos
 2  View video catalogue          7  Explain a recommendation
 3  View user watch history       8  View dataset statistics
 4  View user interests           9  Evaluate recommendation model
 5  Personalized recommendations 10  Exit

11  Find similar users           15  ALS recommendations
12  Behaviour-based videos       16  Compare five models
13  User KNN recommendations     17  Explain collaborative result
14  Item KNN recommendations     18  Interaction matrix statistics
19  Hybrid simulator             20  Live feedback session
21  Phase 3 benchmark results
22  Semantic Video Search        23  Semantic Recommendations
24  Multilingual Search          25  Semantic Similar Videos
26  Compare TF-IDF and Semantic  27  Semantic Hybrid Recommendations
28  GPU Status and Performance   29  Diversity Experiment
30  Phase 4 Benchmark Results
31  Create Local User            32  Start / Resume / End Session
33  Record Watch Activity        34  Like / Dislike / Creator Actions
35  Search and Select Video      36  View Live Interest Profile
37  Short-Term Memory            38  Long-Term Memory
39  Detect Interest Changes      40  Real-Time Recommendations
41  Before / After Feedback      42  Behaviour Analytics and Privacy
43  Run Behaviour Simulation     44  Reset Selected Experiment
45  Run Phase 5 Evaluation       46  Advanced AI Recommendations
47  Learning-to-Rank             48  Explain Ranking Decision
49  Feature Importance           50  Detect Interest Drift
51  Interest Adaptation Simulator
52  Diversity Optimization       53  Exploration Simulator
54  Compare Ranking Models       55  Run Offline A/B Experiment
56  Performance Benchmark        57  Phase 6 Evaluation"""


def show(frame, paginate=False):
    if frame.empty:
        print("No history yet. Try personalized recommendations for popular picks.")
        return
    if paginate:
        pages = (len(frame)+14)//15
        page = int(input(f"Page 1-{pages} [1]: ") or 1)
        if not 1 <= page <= pages:
            raise ValueError("Page out of range")
        frame = frame.iloc[(page-1)*15:page*15]
    print(frame.to_string(index=False, float_format=lambda x: f"{x:.6f}"))


def main():
    v, e = load()
    engine = Engine(v, e)
    behaviour = None
    semantic = None
    models = None
    while True:
        print(MENU)
        try:
            choice = input("Select: ").strip()
            if choice in {str(n) for n in range(46,58)}:
                from src.ranking.console import handle
                handle(choice,show)
                continue
            if choice in {str(n) for n in range(31,46)}:
                from src.behaviour.console import Console
                if behaviour is None:
                    behaviour=Console(v,e)
                behaviour.handle(choice,show)
                continue
            if choice in {str(n) for n in range(22,31)}:
                from src.recommendation.semantic_console import SemanticConsole
                if semantic is None:
                    semantic = SemanticConsole(v,e)
                semantic.handle(choice,show)
                continue
            if choice in ("19","20"):
                from src.recommendation.simulator import simulator
                simulator(v,e,live=choice=="20")
                continue
            if choice=="21":
                import pandas as pd
                from src.preprocessing.data import ROOT
                results = pd.read_csv(ROOT/"reports/phase_3_evaluation.csv")
                show(results[["model","P10","R10","NDCG10","HR10","coverage","mean_ms"]])
                continue
            if choice in {str(i) for i in range(11,19)}:
                from src.recommendation.console import demo, handle
                if models is None and choice != "16":
                    models = demo(v,e)
                handle(choice, models, show)
                continue
            if choice == "10":
                print("Goodbye")
                break
            if choice in ("3", "4", "5", "7"):
                uid = input("User ID (U0001 or NEW): ").strip().upper()
                engine.user(uid)
            if choice in ("6", "7"):
                vid = input("Video ID (V0001): ").strip().upper()
            if choice == "1":
                show(e.groupby("user_id").size().reset_index(name="views"), True)
            elif choice == "2":
                show(v[["video_id", "category", "title", "duration_seconds"]], True)
            elif choice == "3":
                show(e[e.user_id == uid].iloc[::-1][["timestamp", "video_id", "category",
                     "watch_percentage", "liked", "disliked", "shared", "skipped"]], True)
            elif choice == "4":
                show(engine.get_user_interests(uid))
            elif choice == "5":
                show(engine.get_user_recommendations(uid))
            elif choice == "6":
                show(engine.get_similar_videos(vid))
            elif choice == "7":
                print(engine.explain_recommendation(uid, vid))
            elif choice == "8":
                print(f"{len(v)} videos | {len(engine.users)} users | {len(e)} events")
                show(e.groupby("category").agg(views=("user_id", "size"),
                     avg_watch_pct=("watch_percentage", "mean"), likes=("liked", "sum")).reset_index())
            elif choice == "9":
                show(evaluate(v, e))
            else:
                print("Select 1 to 57.")
        except ValueError as exc:
            print(exc)
        except (EOFError, KeyboardInterrupt):
            break


if __name__ == "__main__":
    main()
