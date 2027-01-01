"""Synthetic simulation only. Dates are UTC."""
from pathlib import Path
import numpy as np
import pandas as pd

DATA = Path(__file__).resolve().parents[2] / "data/synthetic"
TOPICS = {
    "Gaming": "speedrunning|racing games|survival builds|team tactics|puzzle games|aim practice|boss fights|retro games|level design|strategy games",
    "Technology": "robotics|Python automation|phone cameras|Linux desktops|PC building|WiFi networks|AI models|mechanical keyboards|web design|battery life",
    "Finance": "budgeting|index funds|inflation|credit scores|compound interest|cash flow|saving goals|emergency funds|bank fees|tax planning",
    "Education": "study habits|calculus|memory techniques|exam prep|public speaking|creative writing|grammar|geometry|note taking|language learning",
    "Daily Vlogs": "morning routines|college life|family dinners|room makeovers|weekend errands|cafe shifts|city walks|commuting|meal prep|moving house",
    "Comedy": "office jokes|standup|improv|sibling pranks|school sketches|parodies|awkward dates|dad jokes|comic timing|pet bloopers",
    "Fitness": "yoga|running|mobility|core workouts|cycling|weight training|swimming|stretching|bodyweight exercises|recovery",
    "Science": "black holes|quantum physics|marine biology|genetics|volcanoes|electricity|robot motion|climate science|solar eclipses|chemistry experiments",
    "Travel": "Himalayan treks|Goa beaches|Tokyo trains|desert camping|island hopping|street food|backpacking|heritage walks|road trips|wildlife safaris",
    "Entertainment": "film reviews|dance battles|stage magic|animation|music festivals|movie trailers|celebrity interviews|drama series|theatre|talent shows"
}
ANGLES = ["A closer look at", "My first week with", "Behind the scenes of",
          "The best of", "What surprised me about", "A quick intro to",
          "Five questions about", "Revisiting", "A fresh take on", "The story of"]
FORMATS = {
    "Quick highlights": "Catch the key moments in this short recap",
    "Deep dive": "Follow a detailed breakdown with examples and context",
    "Viewer Q&A": "We answer viewer questions and clear up common misconceptions",
    "Creator diary": "Hear personal observations and lessons from the shoot",
    "Expert reactions": "Guests share opinions and explain what stood out"
}


def generate(seed=7445):
    rng = np.random.default_rng(seed)
    videos, users, events = [], [], []
    start = pd.Timestamp("2025-01-01")
    for c, (category, topics) in enumerate(TOPICS.items()):
        for topic in topics.split("|"):
            for angle in ANGLES:
                for fmt, detail in FORMATS.items():
                    length = int(rng.integers(30, 181) if fmt.startswith("Quick")
                                 else rng.integers(240, 1801))
                    videos.append((f"V{len(videos)+1:04}", f"{angle} {topic} - {fmt}",
                                   f"{detail} about {topic} in our {category} series.",
                                   category, f"{category}, {topic}, {fmt}", length,
                                   start - pd.Timedelta(days=int(rng.integers(1, 366))),
                                   f"C{c*30+rng.integers(1,31):03}"))
    for i in range(1, 1001):
        uid = f"U{i:04}"
        primary, secondary = rng.choice(10, 2, replace=False)
        favorite = int(rng.integers(10))
        users.append((uid, list(TOPICS)[primary], list(TOPICS)[secondary],
                      list(TOPICS.values())[primary].split("|")[favorite]))
        seen = set()
        times = np.sort(rng.choice(365*86400-50*1801, 50, replace=False)) + np.arange(50)*1801
        for sec in times:
            while True:
                roll = rng.random()
                cat = primary if roll < .50 else secondary if roll < .75 else rng.integers(10)
                topic = favorite if cat == primary and rng.random() < .45 else rng.integers(10)
                j = cat*500 + topic*50 + rng.integers(50)
                if j not in seen:
                    seen.add(j)
                    break
            affinity = .83 if cat == primary else .60 if cat == secondary else .23
            pct = np.clip(rng.normal(affinity + .10*(topic == favorite), .20), .01, 1)
            length = videos[j][5]
            watched = max(1, round(length*pct))
            pct = watched/length
            liked = rng.random() < .55*pct**2 and pct >= .20
            disliked = not liked and rng.random() < .35*(1-pct)**2
            events.append((uid, videos[j][0], watched, round(100*pct, 2), int(liked),
                           int(disliked), int(not disliked and rng.random() < .16*pct**3 and pct >= .20),
                           int(pct < .20), start + pd.Timedelta(seconds=int(sec))))
    for name, rows, fields in [
        ("videos", videos, "video_id title description category tags duration_seconds upload_date creator_id"),
        ("users", users, "user_id primary secondary favorite_topic"),
        ("interactions", events, "user_id video_id watch_duration watch_percentage liked disliked shared skipped timestamp")
    ]:
        pd.DataFrame(rows, columns=fields.split()).to_csv(DATA/f"synthetic_{name}.csv", index=False)


if __name__ == "__main__":
    generate()
