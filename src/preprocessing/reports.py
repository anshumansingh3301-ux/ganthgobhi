import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from src.preprocessing.data import ROOT, load


def report():
    v, e = load()
    v.to_csv(ROOT/"data/processed/synthetic_features.csv", index=False)
    e.to_csv(ROOT/"data/processed/synthetic_events.csv", index=False)
    pref = e.groupby(["user_id", "category"]).weight.sum().unstack(fill_value=0).clip(lower=0)
    pref = pref.div(pref.sum(axis=1).replace(0, 1), axis=0)
    pref.to_csv(ROOT/"reports/synthetic_preferences.csv")
    groups = e.groupby("category")
    stats = [
        ("catalogue", "Videos in each category", v.category.value_counts(), "videos"),
        ("interests", "Top inferred interest per user", pref.idxmax(axis=1).value_counts(), "users"),
        ("watch", "Average share of each video watched", groups.watch_percentage.mean(), "%"),
        ("engagement", "Views with a like or share",
         e[["liked","shared"]].max(axis=1).groupby(e.category).mean()*100, "%"),
        ("most_watched", "Total viewing time", groups.watch_duration.sum()/3600, "hours")]
    for name, title, series, unit in stats:
        fig, ax = plt.subplots(figsize=(10, 5.6))
        s = series.sort_values()
        bars = ax.barh(s.index, s, color="#147e78", height=.62)
        ax.bar_label(bars, fmt="%.1f" if unit in ("%", "hours") else "%d", padding=6)
        ax.set_xlim(0, s.max()*1.18)
        ax.set_xlabel(unit)
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0, pad=8)
        fig.subplots_adjust(left=.2, right=.96, top=.80, bottom=.13)
        fig.text(.06,.92,"GanthGobhi    /    SYNTHETIC DATA    /    2025", color="#147e78", weight="bold")
        fig.text(.06,.85,title, fontsize=18, weight="bold", color="#142d43")
        fig.savefig(ROOT/f"reports/{name}.png", dpi=150)
        plt.close(fig)


if __name__ == "__main__":
    report()
