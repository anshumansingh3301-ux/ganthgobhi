# Feature engineering

Raw event se prediction ke waqt usable number banane ko feature engineering kehte hain. Snapshot upload date aur timestamp par strict less-than lagata hai. Cutoff ke baad ke outcomes sirf evaluation aur target construction mein hain. Static embeddings catalogue text represent karte hain.

| Family | Model fields | Meaning |
|---|---|---|
| Catalogue | category, creator, duration, age | Stable catalogue ke factor codes, seconds aur days |
| Aggregate | popularity, engagement, novelty | Past count, mean interaction weight aur smoothed negative log2 frequency |
| Affinity | historical_affinity, recent_affinity, session_affinity, creator_affinity, topic_affinity | Signed category, creator aur topic weights normalized by absolute mass. Recent mein 10 events aur 14-day half-life, session proxy mein last 3 |
| Context | repetition, recent_similarity, mean_similarity, change | Last 8 mein topic repeat count, last 5 positive embeddings se max aur mean cosine, recent minus historical |
| User | frequency, completion, skip_rate, interest_diversity, activity, recency, js | 30-day count, 90% completions ka fraction, skips, distinct positive categories, total count, last activity days, distribution divergence |
| Retrieval | rrf, semantic, tfidf, item_knn, user_knn, als, pop_signal | Pre-cutoff base scores aur rank fusion |

Cold profile mein empty affinity zero aur recency sentinel 999 hai. Synthetic session labels absent hain. Behaviour baseline date ko session proxy maanta hai. Local session mode mein current SQLite session distribution se extra score aata hai. Local interaction summary aur training CSV ke units different hain, isliye local ranking experimental hai. Catalogue mappings change karne se pehle retrain aur validate karein.

## SQLite update lifecycle

Migration 4 profile_revisions add karti hai. Event ledger authoritative hai. Per-user revision aur event batch ek transaction mein commit hote hain. Warm user ke liye counters, watch maxima, flags aur signal map incremental hain. Cache 16 users, 64 recent entries per user, 128 sessions aur 20,000 combined view/exposure keys ke baad eviction use karta hai. Cold miss par indexed uid, ts, seq replay hota hai. Late events warm state invalidate karte hain. Cross-instance revision mismatch par fresh read hota hai. Time decay aur analytics state read par aggregates se bante hain, isliye read cost constant assume na karein.

Session end, late warm event, export aur Store.rebuild(uid) durable projections refresh karte hain. Direct snapshot table mid-session stale ho sakti hai. Current state ke liye Store.state use karein. Benchmark isolated SQLite mein progress events seed karta hai, phir 10 incremental aur 10 forced-rebuild click writes time karta hai. Same database mein second pass ke pehle 10 extra clicks hain. RSS poore process ka hai. Rebuild equality same timestamp par check hoti hai. Ye single-process local measurement hai.
