# GanthGobhi | Backend architecture

FastAPI REST requests aur WebSocket dono handle karta hai. Windows launcher ek Uvicorn worker ko 127.0.0.1 par start karta hai. Startup par Alembic schema upgrade aur blank database mein 5,000 synthetic catalogue rows import hoti hain. /health/ready database aur catalogue check karta hai. Model pehle feed par lazily initialize hota hai.

| File | Responsibility |
|---|---|
| backend/app/main.py | Lifespan, explicit origins, request body limits, errors, IDs, socket and OpenAPI |
| config.py, auth.py | Settings, rate limits, Argon2id, JWT, refresh sessions and RBAC |
| schema.py, database.py, backend/migrations | SQLAlchemy Core, foreign keys, pool and versioned migrations |
| activity.py | Transactional events, history, preferences, sessions, analytics |
| serving.py | Phase 5 profile reducer, Phase 3 fusion, Phase 4 semantic engine and Phase 6 model |
| routes.py | Feed, search, experiments and administrator operations |
| backend/manage.py, migrate.py | Local provisioning and read-only source migration |
| backend/run.py, benchmark.py, openapi.py | Lifecycle, isolated workload and documentation export |

## Request ka flow

1. Input size, Host aur per-IP rate verify hote hain. Pydantic request fields aur output structures validate karta hai. Bearer token se account identity milti hai.
2. SQLAlchemy connection ek request transaction use karta hai. Failed batch poora rollback hota hai. Idempotency key uid aur event_id ka pair hai. Same payload retry duplicate count deta hai. Reused ID par different payload 409 deta hai.
3. Per-user update lock sequence allocate karta hai. Event, projection aur profile revision saath commit hote hain. Prior in-memory counters ke baad sirf naye events apply hote hain. API store aur terminal store alag hain.
4. Cache mein 64 profiles aur 128 ranked responses ki limit hai. Profile key user-specific hai. Feed key mein account, revision, model version aur pool hain. 60 seconds TTL hai. Feedback ke baad old key inaccessible hai. Search clear aur deletion par memory bhi evict hoti hai.
5. 25 recent ranking snapshots account ke saath store hote hain. Same output 60 seconds mein reuse hota hai. Cursor mein random snapshot ID aur offset hai. Server owner, revision, model aur 10-minute lifetime verify karta hai. Normal next_cursor chain mein duplicates nahi aate. Old cursor replay same page return kar sakta hai.
6. Socket committed revision aur active session ko 500 ms interval par check karta hai. Disconnect par loop exit hoti hai. Training status admin-only hai. Heavy sync endpoints worker threads par hain. Serialized inference aur bounded Argon2 concurrency memory pressure reduce karte hain. Redis required nahi hai.

## Model contracts

Optimized is the unchanged Phase 3 adaptive configuration. New API identities ke liye synthetic IDs assume nahi hote. Phase 5 folded text, item, user, ALS aur popularity vectors Phase 3 fusion ko dete hain. Preferences cold popularity channel ko adjust karti hain. Semantic six-source fusion use karta hai. Behaviour aur session live profile scores use karte hain. Trending historical popularity aur freshness hai. Learned, balanced aur discovery Phase 6 predictions aur feature contributions use karte hain. Local signals ki scale aur recent 64-event proxy offline training distribution se differ karte hain. Phase 6 benchmark API accuracy guarantee nahi karta.

Admin activation allowlisted mode ko running process mein switch karta hai. Restart par optimized restore hota hai. Retraining synthetic history se fresh candidate ko .local/backend/candidates mein save karti hai. Live promotion automatic nahi hai. Status memory mein hai. Single-process thread durable job queue nahi hai.

## Benchmark

python -m backend.benchmark temporary SQLite aur random loopback port use karta hai. Ten synthetic accounts ko distinct likes milte hain. Cold model request ke baad har concurrency par 20 repeated feed reads per client hain. P50, P95 aur P99 measured wall times ke percentiles hain. CPU process CPU seconds divided by elapsed and logical processors hai. RSS end sample hai. GPU numbers nvidia-smi ke device-wide before/after samples hain. Cached reads, single machine aur SQLite ki wajah se production capacity infer na karein.
