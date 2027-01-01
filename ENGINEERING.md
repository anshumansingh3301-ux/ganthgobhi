# GanthGobhi – Hybrid Video Recommendation System

**Discover What You Love.**

Repository name · `ganthgobhi` · [Brand assets](brand/README.md) · [RC4 compatibility](docs/RC4.md)

**v1.0.0-rc.4** · AI-assisted engineering portfolio · Private playable recommendations, simulator and creator analytics

![GanthGobhi landing page](screenshots/landing-1440.png)

Creators often have disconnected reports, while feed users rarely see how ranking signals interact. GanthGobhi brings together a video discovery simulator, a ranking laboratory and a separate analytics workspace. Adjust retrieval weights, inspect recommendation explanations, import authorized channel reports and plan a follow-up experiment. This is a local demonstration with experimental models. It has no access to platform ranking algorithms.

**Playback coverage in RC3** · [Playback timing, coverage and measured speeds](docs/PHASE_12.md)

A private player's watch time measures elapsed playback. Completion uses unique timeline coverage, so changing speed, jumping ahead or replaying a segment cannot multiply progress. Open a private video to see elapsed, played, unique and skipped seconds, plus replays.

**New in RC2** · [Playable feed audit and browser evidence](docs/PHASE_11.md)

Use a personal local account, select interests and import authorized videos with title, category, creator and tags. On Home choose Personal Video Library for chronological playback or Personalized Playable Feed for ranking. Select Diversity, watch a clip, like or skip it and choose Refresh my feed. Synthetic Simulator remains available for experiments.

**Quick links** · [Windows setup](INSTALL.md) · [Release evidence](docs/RELEASE_AUDIT.md) · [ML report](docs/MODELS_RC.md) · [API schema](reports/openapi.json) · [Security](SECURITY.md) · [Deployment](docs/DEPLOYMENT.md) · [Licenses](docs/LICENSES.md)

## Run it

Use Python 3.11, Node with npm, FFmpeg and FFprobe. Extract the full source to a new Windows folder and run the installer once. Existing installations can open START_GANTHGOBHI.bat. Use STOP_GANTHGOBHI.bat before switching configurations.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\INSTALL.ps1
.\START_GANTHGOBHI.bat
```

[Home](http://127.0.0.1:5173) → Explore Demo → AI Playground → Creator Studio. In normal mode choose Load four demo channels. For an isolated text-only ranking configuration use .\START_GANTHGOBHI.bat -Showcase with the normal service stopped. The smaller Demo ZIP defaults to that mode and does not require torch or MiniLM. The standalone sample is a six-second generated clip. Catalogue entries are synthetic metadata. Personal MP4/WebM playback is separate.

[FastAPI reference](http://127.0.0.1:8000/docs) · [Readiness](http://127.0.0.1:8000/api/v1/health/ready) · [Studio](http://127.0.0.1:5173/creator). The API uses bearer authentication and scoped refresh sessions. The local UI proxies HTTP and WebSocket traffic. For Docker supply the private environment values described in [deployment](docs/DEPLOYMENT.md), then run docker compose config --quiet and docker compose up --build. Local container execution is unverified.

## How it fits together

```mermaid
flowchart LR
  UI[React and TypeScript] -->|HTTP and WebSocket| API[FastAPI]
  API --> A[Auth and history]
  API --> R[Candidate retrieval and ranking]
  R --> C[5,000 synthetic catalogue items]
  API --> S[Creator Studio]
  S --> F[CSV and XLSX ingestion]
  S --> P[Insights and reports]
  A --> D[(SQLite or PostgreSQL)]
  S --> D
  API --> M[Private FFmpeg media]
  M --> I[Per-account TF-IDF and multilingual embeddings]
  I --> B[Private ranking and similar videos]
  A --> B
```

- TF-IDF, user and item neighbours, implicit ALS, rank fusion, MiniLM and adaptive hybrid approaches generate or combine signals. Time-aware profiles and diversity policies are configurable. LightGBM LambdaMART is experimental. The default remains the optimized hybrid.
- Studio handles duplicate periods, metrics with missing values, timestamp retention, thumbnail comparisons, semantic topic clusters, experiments, calendar and local PDF/CSV generation. YouTube and Instagram connectors require separate authorization.
- Python, NumPy, pandas, SciPy, scikit-learn, PyTorch, SQLAlchemy, Alembic, FastAPI, React, TypeScript, Vite, Recharts, Zustand and Playwright form the main stack.

![Creator Studio](screenshots/studio.png)

[Ranking lab](screenshots/lab.png) · [Mobile landing](screenshots/landing-390.png) · [Mobile Studio](screenshots/mobile-studio.png) · [YouTube template](examples/YouTube.csv) · [Instagram template](examples/Instagram.csv)

## Evidence

Seeded synthetic histories contain 50,000 initial interactions. Time-split features and labels precede a 400-user held-out evaluation. Learned ranking achieved NDCG@10 of 0.08317 vs 0.07927 for the optimized hybrid, with catalogue coverage of 33.78% vs 43.72%. The paired 95% interval for the difference includes zero. No live accuracy or business impact is inferred. [See separate protocols and limitations](docs/MODELS_RC.md).

![Model comparison](docs/benchmark.svg)

RC1 was rehearsed locally with 139 Python tests, 3 frontend unit tests and 11 full browser journeys, plus a separate isolated demo journey. See [contributing](CONTRIBUTING.md) for checks. Standard CI uses a smaller CPU subset. Future work includes provider approvals, physical device checks, measured load tests, external review, server-side pagination and multi-worker coordination. No commercial or public deployment is claimed.

## Historical development notes

The material below preserves earlier phase decisions and benchmarks. Use the RC links above for current setup and status.


## Phase 9

Open [Creator Studio](http://127.0.0.1:5173/creator) after starting START_GANTHGOBHI.bat. The existing checkout uses .venv on Windows. For a fresh copy install requirements.txt in Python 3.11, restore the local encoder as described below and keep Node, npm and FFmpeg on PATH. The launcher checks Studio modules, installs frontend dependencies on first use and builds changed sources. Use stop_recmind.ps1 before restarting after an upgrade.

Choose Explore demo → Creator Studio → Load four demo channels to try 400 synthetic posts. Temporary accounts expire. Register for a persistent workspace. Create one private profile per channel. Local SQLite is the default. Revision 0003 adds separate creator tables. No auto publishing or paid API is required.

[YouTube guide](docs/YOUTUBE_IMPORT_GUIDE.md) · [Instagram guide](docs/INSTAGRAM_IMPORT_GUIDE.md) · [Metrics and limitations](docs/CREATOR_ANALYTICS.md) · [Experiment guide](docs/EXPERIMENT_GUIDE.md) · [OAuth setup](docs/OAUTH_SETUP.md) · [Hinglish interview guide](docs/PHASE_9_LEARNING.md)

## Phase 8 application and setup
React video discovery, private local playback and a live recommendation playground. All app services bind to loopback.

**Windows shortcut** — double-click START_GANTHGOBHI.bat. Default [frontend](http://127.0.0.1:5173), [FastAPI](http://127.0.0.1:8000) and [Swagger](http://127.0.0.1:8000/docs). Use printed ports if busy. Explore demo starts a temporary simulator account. Register a personal account for imports. The terminal app and previous model settings remain available.

## Existing Windows checkout

~~~powershell
# Run from the project root
.\START_GANTHGOBHI.bat
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\check_recmind.ps1
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\stop_recmind.ps1
~~~

## Fresh extracted archive

Use Python 3.11, Node.js with npm, FFmpeg and FFprobe on PATH. Tested Node 26.13.0 and npm 11.20.0. From the extracted GanthGobhi folder, create .venv with py -3.11 -m venv .venv and follow [CPU/GPU and pinned model setup](docs/GPU_SETUP.md) with requirements.txt. The archive excludes the environment, external model caches, node_modules, generated builds, databases and all video files. npm ci and npm run build run via the launcher on first use. Allow time and internet access for missing dependencies and model downloads. Initial browser setup and local development use SQLite. Review [PostgreSQL setup](docs/POSTGRESQL_SETUP.md) for optional external database configuration.

## Guides

[User guide](docs/USER_GUIDE.md) · [Frontend architecture](docs/FRONTEND_ARCHITECTURE.md) · [Component and route index](docs/UI_COMPONENTS.md) · [Local playback](docs/LOCAL_VIDEO_IMPORT.md) · [Algorithm playground](docs/ALGORITHM_PLAYGROUND.md) · [25 questions in Hinglish](docs/PHASE_8_LEARNING.md)

## Reproduce

~~~powershell
$py=".\.venv\Scripts\python.exe"
$env:RECMIND_INTEGRATION="1"
& $py -m pytest tests backend/tests -q
Push-Location frontend
npm.cmd ci
npm.cmd run build
Pop-Location
& $py -m backend.browser_qa
~~~

The full Python run needs the isolated PostgreSQL URLs described in POSTGRESQL_SETUP.md. Chrome QA uses two available loopback ports 5188 and 8018, a temporary database, original FFmpeg test patterns, an isolated admin fixture and installed Chrome. It regenerates screenshots under reports/phase_8_screens. Run through backend.browser_qa to provision all fixtures. No account from the regular backend is needed.

[Integration report](reports/phase_8_integration.md) · [OpenAPI](reports/phase_8_openapi.json) · [Test summary](reports/phase_8_summary.json) · [Browser screenshots](reports/phase_8_screens)

Historical notes below describe the earlier releases. Browser API changes, scoped cookies and local media support are documented in the Phase 8 guides above.

---

# GanthGobhi | Phase 7

Local FastAPI recommendation backend on Windows. Existing terminal demo and previous model choices stay available. No frontend or playable video assets included.

## Start

Double-click start_backend.bat or use PowerShell. Existing checkout already has the dependencies. Fresh extracted ZIP ke liye Python 3.11 virtual environment banayein aur [CPU/GPU setup](docs/GPU_SETUP.md) ke instructions ke saath requirements.txt install karein. FastAPI, Uvicorn, Pydantic Settings, Psycopg binary, Alembic, pwdlib Argon2, PyJWT, HTTPX, websockets, pytest-asyncio aur Ruff versions pinned hain. Large pretrained encoders first use par separately required hain.

~~~powershell
# Run from the project root
.\start_backend.bat
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\check_backend.ps1
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\demo_api.ps1
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\stop_backend.ps1
~~~

Default http://127.0.0.1:8000 with [Swagger](http://127.0.0.1:8000/docs) and [ReDoc](http://127.0.0.1:8000/redoc). Busy port par launcher actual URL print karta hai. demo_api.ps1 temporary trial account create karke watch, like, ranking explanation aur logout exercise karta hai, phir apna account delete karta hai. Default SQLite API store .local/backend/api.sqlite mein hai. PostgreSQL path temporary PostgreSQL 16.2 par verify hua, persistent server installed nahi hai.

[API and endpoint index](docs/API_DOCUMENTATION.md) | [Authentication and demo accounts](docs/AUTHENTICATION.md) | [Backend architecture](docs/BACKEND_ARCHITECTURE.md) | [PostgreSQL transfer](docs/POSTGRESQL_SETUP.md) | [Future client contract](docs/FRONTEND_INTEGRATION.md) | [25 questions](docs/PHASE_7_LEARNING.md)

## Verify

~~~powershell
$py=".\.venv\Scripts\python.exe"
& $py -m pip check
$env:RECMIND_INTEGRATION="1"
& $py -m pytest tests backend/tests -q
& $py -m backend.openapi
& $py -m backend.benchmark
~~~

PostgreSQL integration tests skip when temporary test URLs are absent. Full local QA with disposable databases passed 105 tests. Benchmark and documentation commands regenerate Phase 7 artifacts. [Summary](reports/phase_7_summary.json) | [Benchmark CSV](reports/phase_7_benchmark.csv) | [OpenAPI](reports/phase_7_openapi.json) | [Postman](reports/phase_7_postman.json) | [Example](reports/phase_7_sample.json)

---

# GanthGobhi | Phase 6

Windows local research build. Validated optimized hybrid default unchanged. New CPU dependency LightGBM 4.6.0. Existing checkout mein PowerShell se run karein. Fresh ZIP ke liye pehle [environment and encoder setup](docs/GPU_SETUP.md) dekhein. Embedding cache aur private databases archive se excluded hain.

~~~powershell
# Run from the project root
$py = ".\.venv\Scripts\python.exe"
& $py main.py
~~~

Menu 46-48 recommendations aur actual contributions, 49-51 gain aur drift, 52-54 diversity, simulation aur comparisons, 55 offline A/B, 56 isolated SQLite benchmark aur 57 frozen evaluation dikhata hai. Synthetic U0997 default example hai. Existing local profile ke liye local:<id> use karein. Session mode current session preference bhi use karta hai. Model cache warm hone ke baad bhi first request par base models initialize hote hain.

[25 interview answers](docs/PHASE_6_LEARNING.md) | [Ranking protocol](docs/LEARNING_TO_RANK.md) | [30 features and SQLite migration](docs/FEATURE_ENGINEERING.md) | [Drift and diversity](docs/INTEREST_DRIFT.md) | [Bandits](docs/EXPLORATION_STRATEGIES.md)

## Reproduce

Ye commands project copy mein chalayein agar delivered Phase 6 outputs preserve karne hain. Evaluation commands Phase 6 ke trained files, config aur reports regenerate karte hain.

~~~powershell
$env:RECMIND_INTEGRATION = "1"
& $py -m pytest -q
& $py -m src.evaluation.phase6
& $py -m src.evaluation.lab6
& $py -m src.evaluation.controls6
& $py -m src.evaluation.charts6
~~~

[Results](reports/phase_6_evaluation.csv) | [Summary](reports/phase_6_summary.json) | [Paired and assigned comparisons](reports/phase_6_vs_optimized.csv) | [Intervals](reports/phase_6_intervals.csv) | [Test evidence](reports/phase_6_tests.txt)

400 synthetic histories par learned HR10 50%, optimized 48.5%, RRF 47%. Learned NDCG10 0.08317 vs optimized 0.07927 ka paired interval zero cover karta hai. Balanced category diversity 4.53%, HR10 49.75%. Zero-history HR10 0% raha. Sampled training aur next-quarter evaluation ka Phase 5 next-event test se direct uplift compare na karein. MovieLens ratings-only results separate [Phase 5 report](reports/phase_5_movielens.json) mein hain. Phase 6 training mein MovieLens data use nahi hua.

Phase 6 code src/ranking mein, evaluation src/evaluation ke phase6, lab6, controls6 aur charts6 modules mein hai. main.py, src/behaviour/features.py, src/behaviour/store.py, requirements.txt aur README updated hain. Models rank6.txt aur rank6.npz, config/ranking_config.json aur tests/test_phase6.py included hain. SQLite migration 4 aur lazy projections ke liye updated feature guide earlier projection timing ko supersede karti hai.

---

# GanthGobhi | Phase 5

Local video behaviour tracking and session-aware recommendations. Existing options 1–30, original datasets, saved ALS model and validation-selected Phase 3 default remain available. Phase 5 is a separate local interaction workflow.

[Hinglish guide and 20 interview answers](docs/PHASE_5_LEARNING.md) · [Event contract](docs/EVENT_ARCHITECTURE.md) · [Schema](docs/DATABASE_SCHEMA.md) · [Personalization and experiments](docs/REALTIME_PERSONALIZATION.md) · [Privacy](docs/DATA_PRIVACY.md)

## Run

Open PowerShell in the installed project. For a fresh ZIP follow [GPU and CPU installation](docs/GPU_SETUP.md) first, including model downloads. The updated requirements include SQLAlchemy 2.0.59 and greenlet 3.5.6. The archive intentionally excludes personal data, experimental databases and downloaded model weights.

~~~powershell
# Run from the project root
$py = ".\.venv\Scripts\python.exe"
& $py main.py
~~~

For a reproducible demonstration choose 43. It uses a new experimental database. For personal experiments choose 31 and optionally enter comma-separated category names such as Gaming, Technology. Save your generated pseudonym. Select 32 and press Enter twice to start. Use 40, then 33 or 34 and 41. On a later run choose 32, enter the ID and select an open session by number.

| Options | Features |
|---|---|
| 31–32 | Create, select, start, resume or close a local session |
| 33–35 | Record playback, likes, dislikes, creator actions or local keyword searches |
| 36–39 | Live, short and long memory and confirmed shifts |
| 40–41 | Relevance or balanced feed and the two latest displayed lists |
| 42 | Analytics, export, retention pruning and user deletion |
| 43–44 | Isolated gaming-to-technology demonstration and selected experiment reset |
| 45 | Rebuild synthetic replay reports and figures |

The CLI records manually submitted activity and shown lists in these local menus. Enter cumulative seconds actually watched, excluding jumps. Session controls and privacy confirmations are described in the privacy guide. Search terms may be sensitive. Keep .local private. Options 43 and 45 replace generated synthetic reports. Running 45 also writes the selected Phase 5 configuration.

## Reproduction

~~~powershell
& $py -m src.behaviour.ranker
& $py -m src.evaluation.phase5
& $py -m src.evaluation.charts5
& $py -m pytest -q
$env:RECMIND_INTEGRATION="1"
& $py -m pytest -q
~~~

Optional research benchmark under [GroupLens terms](https://files.grouplens.org/datasets/movielens/ml-100k/README) only. Use the module src.evaluation.movielens5 with the same interpreter. Raw ratings must remain outside distributions. F. Maxwell Harper and Joseph A. Konstan (2015), [The MovieLens Datasets: History and Context](https://doi.org/10.1145/2827872). The separate bias estimator obtained RMSE 1.0366 versus 1.1191 for the training mean on 20,001 subsequent ratings.

## Findings

![Next-event model comparison](reports/phase_5_comparison.png)

Seven methods scored 1,400 requests before observing each target, including 745 positive next items. Phase 3 RRF led mean NDCG@10 at 0.04158. Dynamic behaviour scored 0.03461 versus 0.03442 for Phase 3 adaptive. The paired user bootstrap interval for the difference includes zero. Balanced discovery raised category diversity from 1.71% to 21.86% but reduced hit rate from 7.79% to 3.09%. These next-item results are distinct from earlier whole-period benchmarks. The synthetic ranking study cannot establish real viewer engagement gains.

![Simulated adaptation](reports/phase_5_adaptation.png)

The local script changed from ten gaming picks to ten technology picks. Twenty established gaming-heavy histories reacted more slowly. After ten scripted steps none reached six technology slots. Balanced mode averaged 4.85 technology picks, versus 1.30 for dynamic ranking. A five-per-category soft limit affects this comparison.

[Replay CSV](reports/phase_5_evaluation.csv) · [Summary JSON](reports/phase_5_summary.json) · [Bootstrap](reports/phase_5_bootstrap.csv) · [Cold start](reports/phase_5_cold.csv) · [Test results](reports/phase_5_tests.txt)

## Phase 4 reference

Local semantic search, multilingual retrieval and explainable six-signal recommendations for 5,000 synthetic videos. Includes the previous baseline models, live simulator and historical evaluation. Phase 3 remains the validation-selected default.

[GPU setup and model download](docs/GPU_SETUP.md) · [Semantic architecture](docs/SEMANTIC_ARCHITECTURE.md) · [Hinglish learning guide and 20 interview answers](docs/PHASE_4_LEARNING.md)

## Start here

In the existing Windows installation run these commands.

~~~powershell
# Run from the project root
$py = ".\.venv\Scripts\python.exe"
& $py main.py
~~~

For a fresh ZIP follow [GPU setup](docs/GPU_SETUP.md) first. The archive omits downloaded model files, vector caches, virtual environments and credentials. The first download uses the two official Apache 2.0 model repositories. Keep the included CSVs and configuration files. The Phase 1 generator is unnecessary.

| Option | Function |
|---|---|
| 1–21 | Previous menus, including the unchanged default hybrid and feedback simulator |
| 22 | English semantic search using all-MiniLM-L6-v2 |
| 23 | Semantic recommendations with history matches. Try U0001 or NEW |
| 24 | Multilingual search. Try कॉलेज की ज़िंदगी |
| 25 | Similar videos. Try V2955 |
| 26 | Compare TF-IDF with multilingual retrieval. Try College ki masti |
| 27 | Six-signal recommendations. Press Enter to explain the first result |
| 28 | Current GPU status and saved device measurements |
| 29 | Maximum relevance, balanced discovery, high diversity, new content or semantic enhanced |
| 30 | Historical and fresh synthetic evaluation results |

## Reproduction

~~~powershell
& $py -m src.evaluation.search4 en
& $py -m src.evaluation.search4 multi
& $py -m src.evaluation.phase4
& $py -m src.evaluation.charts4
& $py -m src.evaluation.concentration4
& $py -m pytest -q
$env:RECMIND_INTEGRATION="1"
& $py -m pytest -q
~~~

These scripts overwrite generated Phase 4 reports. The evaluation script rewrites config/semantic_weights.json from validation and regenerates the separate continuation with seed 409172. It does not change the original CSVs. The default test run skips three integration cases. The complete suite checks actual pretrained inference, CPU/GPU agreement when available and a simulated CUDA memory failure. See [test output](reports/phase_4_tests.txt).

## Results and decision

Full title, description, category and tags with the English MiniLM encoder and a signed weighted-average user vector won the embedding comparison (validation NDCG@10 0.072206). The best semantic hybrid used 25 candidates per source and adaptive weights of 40% semantic, 20% TF-IDF, 20% item KNN, 10% user KNN, 8% ALS and 2% popularity. Validation NDCG@10 of 0.074544 fell below Phase 3's 0.076577. No default switch was made.

![Historical and fresh ranking results](reports/phase_4_performance.png)

On the new synthetic continuation, six-signal adaptive NDCG@10 was 0.072979 against 0.072746 for Phase 3 adaptive. The paired 95% difference interval was [−0.005354, 0.005587]. Phase 3 RRF led the new benchmark at 0.083340. Semantic-only retrieval beat TF-IDF by 0.024663 on NDCG with a paired interval of [0.017650, 0.031742]. The new events use the same simulated users and similar behaviour assumptions. Generalization to real viewers is untested.

Phase 3 candidate unions spanned ten categories on average, yet 96.2% of top-ten lists contained only one category. Multiple models reinforce the same dominant interest. Six-signal adaptive produced 96.8% single-category lists. High diversity reduced that fraction to 88.2% and raised mean distinct topics from 1.44 to 2.83. Category diversity remained low, and NDCG fell to 0.062146. Stronger penalties cannot introduce new topics absent from the eligible pool.

The search benchmark uses five topic proxies per language and excludes six unmatched intents. Multilingual P@10 was 82% for English, 76% for Hindi and 80% for Hinglish. The query “Stage par bolna kaise seekhe” returned stage magic rather than public speaking. Read [individual search results](reports/phase_4_search_multi.json) before drawing conclusions.

[Full metrics](reports/phase_4_evaluation.csv) · [Validation](reports/phase_4_validation.csv) · [Metadata comparison](reports/phase_4_metadata.csv) · [Paired intervals](reports/phase_4_bootstrap.csv) · [Cold start](reports/phase_4_cold.csv) · [U0001 explanations](reports/phase_4_sample.json)

## Phase 3 reference

Explainable hybrid video recommendations on an entirely synthetic dataset. CPU only. No account or API key needed.

[Architecture and evaluation protocol](docs/HYBRID_ARCHITECTURE.md) · [Hinglish guide and 20 interview questions](docs/PHASE_3_LEARNING.md) · [Evaluation CSV](reports/phase_3_evaluation.csv) · [Experiment summary](reports/phase_3_summary.json)

## Launch on Windows

Open PowerShell in the extracted project folder. On a fresh copy run the first two commands once. The local installation already has its environment.

~~~powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
~~~

The included CSVs and saved configurations are ready to use. Reproducing Phase 3 does not require regenerating any datasets.

| Menu | Try it |
|---|---|
| 19 | Select U0001, run compare, then explain and enter V2959. Use weights with five space-separated values in content, item, user, ALS, popularity order. |
| 20 | Select U0001 and dislike V2959. The next list starts with V2586. Use watch, like, dislike, skip, percent or hide. |
| 21 | Inspect the stored October–December benchmark. Options 1–18 retain earlier workflows. |

The simulator starts in Optimized Hybrid. Use preset and enter Balanced, Content-focused, Collaborative-focused, Discovery-focused, Popularity-focused or Optimized Hybrid. Use toggle with a model name, strategy with weighted/rrf/adaptive, or diversity and exploration with values between 0 and 1. Reset returns to Balanced. Show displays scores. Export saves a new JSON file under reports. Exit and re-enter to select another user. NEW supports an optional exact category. These are local experiments.

## Reproduce the reports

~~~powershell
$py = ".\.venv\Scripts\python.exe"
& $py -m pytest -q
& $py -m src.evaluation.phase3
& $py -m src.evaluation.phase3_charts
~~~

The evaluation command overwrites generated Phase 3 benchmark files and config/hybrid_weights.json. The charts command regenerates the ten PNGs, before/after feedback example and profile statistics. Changes in the simulator never rewrite training data or the selected configuration.

## Findings

36 validation configurations selected adaptive fusion by mean NDCG@10 (0.076577). Base weights are 35% content, 30% item KNN, 20% user KNN, 10% ALS and 5% popularity. Up to 100 candidates per source. History thresholds are 8, 30 and 45. The selected configuration has no exploration or MMR penalty. Adaptive, Optimized and the unreranked control therefore coincide.

![Model benchmark](reports/phase_3_comparison.png)

On 1,000 test users the selected hybrid reached 5.49% P@10, 8.48% R@10, 0.07391 NDCG@10 and 43.5% hit rate. The paired 95% bootstrap interval for NDCG gain over TF-IDF was [0.01964, 0.03533]. RRF achieved 0.07761 test NDCG but the validation choice remains locked. The selected model's category diversity was only 0.96%, compared with 46.92% for standalone TF-IDF with its existing caps. Candidate agreement can repeatedly reward the same preferred topic.

The diversity variant raised category diversity to 1.31% and lowered NDCG by 0.00119, with a paired interval spanning zero. Three-event users had 2.30% P@10 and zero-event users had 0.15% in the separate stress test. Assess diversity, onboarding and preference drift on independent data before deployment. Results reflect one synthetic benchmark, with the same test period previously inspected during Phases 1 and 2.

## Phase 2 reference

Local CPU recommender with content filtering, user and item nearest neighbours and weighted implicit ALS. All examples are synthetic. [Hinglish guide and 15 interview answers](docs/PHASE_2_LEARNING.md)

## Quick start

~~~powershell
# Run from the project root
$py = ".\.venv\Scripts\python.exe"
& $py main.py
~~~

Options 1–10 retain Phase 1. Use 11 for users like U0001, 12 for co-watch neighbours of V0001, 13–15 for user KNN, item KNN and ALS lists, 16 for stored benchmark results, 17 for a contribution breakdown and 18 for full-history matrix statistics. Try option 17 with U0001, item, V2504. NEW is the supported guest. The first collaborative query fits all three models once on full history using the settings from reports/phase_2_summary.json.

For a fresh copy with the included CSVs, create the venv and install requirements as below. Skip dataset generation. Rebuild the benchmark, plots and full-history ALS artifact with these commands.

~~~powershell
& $py -m src.evaluation.phase2
& $py -m src.evaluation.visuals
& $py -m pytest -q
~~~

## Design and configuration

- src/recommendation/collaborative.py implements Collaborative, Weights, blockwise KNN and implicit ALS. src/recommendation/console.py connects them to main.py. src/evaluation/phase2.py defines temporal windows, validation search and measurement. src/evaluation/visuals.py produces the eight phase_2 PNGs. tests/test_phase2.py adds regression tests.
- Sparse CSR stores mean signed feedback for each observed pair after exact duplicate removal. An independent mask excludes all watched, skipped and disliked items even when repeated feedback cancels. Positive event value = 3 × completion fraction + 3 × like + 4 × share. A skip overrides with −2, a dislike with −5. Weights are configurable. KNN votes default to L2 row normalization. Pass normalization=None for raw votes.
- User and item neighbours use positive-only cosine and count shared positive entries n. Require a minimum n, then shrink by n/(n+5). Keep directed top K edges. User votes use neighbours' signed feedback. Item votes use signed seed feedback. Both penalize negative evidence. Positive predictions rank first. Popularity fills gaps, placing zero-score candidates before negative predictions. Model-specific scores have different scales.
- ALS alternates regularized least-squares updates for six rounds with seed 7445. Target 1 for positive entries and 0 otherwise. Confidence is 1 + 2 × absolute mean feedback. Missing entries have confidence 1. Negative observations reinforce a zero target. Dense matrices are limited to embeddings, small normal equations and per-query vectors. Collaborative.load accepts trusted joblib artifacts only. models/phase2_als.joblib is for the full-history demo only.
- Use fit_knn("user"), fit_knn("item") or fit_als() before querying a standalone Collaborative instance. console.demo returns the three fitted models. The methods get_similar_users, get_similar_items, get_user_based_recommendations, get_item_based_recommendations, get_als_recommendations and explain support reuse.

## Validation and test protocol

UTC dates use naive UTC storage. Fit validation models through June 2025 (24,736 events) and validate on July–September (12,739 events, 998 eligible users). Select by mean validation NDCG@10. For each KNN test K of 10/20/50 crossed with minimum overlap 1/2. For ALS test 16/32/64 dimensions crossed with regularization 0.1/1.0. Retest each winner with alternate weights. These 21 runs are in reports/phase_2_validation.csv. Both KNN winners used K=50, minimum 1, like 2, share 3, completion 5, skip −1, dislike −4. ALS chose 64 dimensions, regularization 1 and default weights.

Refit through September on 37,475 interactions. Rank unseen videos uploaded before October 1 for the same 1,000 users. October–December contains 12,525 interactions and 6,485 relevant unseen pairs. Relevance requires at least 75% completion, a like or a share, without a skip or dislike. Phase 1 popularity and TF-IDF retain their original scoring and content diversity caps. Validation settings never use October events. The original Phase 1 benchmark was previously inspected, so reserve new data for future confirmation.

| Model | P@5 | P@10 | R@5 | R@10 | NDCG@10 | HR@10 | Coverage | Diversity |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Popularity | .0016 | .0018 | .001280 | .002947 | .002455 | .018 | .0026 | .718133 |
| TF-IDF | .0484 | .0263 | .037992 | .040971 | .046379 | .243 | .7830 | .469200 |
| User KNN | .0374 | .0306 | .029202 | .047343 | .044194 | .255 | .6110 | .107578 |
| Item KNN | .0358 | .0315 | .027380 | .047870 | .042962 | .270 | .6832 | .134111 |
| ALS | .0296 | .0264 | .024427 | .041460 | .036237 | .222 | .5104 | .148044 |

Hit rate counts users with at least one hit. Diversity is the mean fraction of within-list pairs in different categories. Full fallback means zero positive predictions required a popularity list. Any backfill includes partial fills. Both were zero on this warm cohort. Popularity is the reference policy. The training matrix is 99.2505% sparse. Of pairs with positive overlap, 80.38% of user pairs and 95.15% of video pairs share just one positive entry. Weak links and templated text plausibly favour content at early ranks. No causal claim or real-user lift follows from this simulation.

See reports/phase_2_evaluation.csv and reports/phase_2_summary.json for raw metrics, timing and resource use. Fit times include model construction. Latency measures serial requests to ranked IDs, including model-specific conversion overhead. TF-IDF constructs a DataFrame. Timings are a local single run with numerical thread pools limited to one. Heatmaps show retained directed edges around the first user and item. Blank diagonal entries exclude self-matches.

## Phase 1 reference

A local, CPU-based video recommender for exploring how watch behaviour and text features affect ranking. All catalogue entries, creators, users and events are synthetic. No API keys required.

## Run on Windows

From PowerShell, open the existing installation.

~~~powershell
# Run from the project root
.\.venv\Scripts\python.exe main.py
~~~

Try option 4 with U0001, then option 5 with the same ID. Use option 7 with U0001 and V2985 for an explanation. NEW is a guest. Browse catalogue and history by page number. Option 9 rebuilds the temporal evaluation separately from the full-history demo.

## Reproduce in a fresh checkout

Use Windows x64 and Python 3.11.9. The requirements file pins the complete Windows environment. Regeneration replaces the synthetic CSVs and generated reports.

~~~powershell
py -3.11 -m venv .venv
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install -r requirements.txt
& $py -m pip check
& $py -m src.utils.generate
& $py -m src.preprocessing.reports
& $py -m pytest -q
& $py -m src.evaluation.metrics
& $py main.py
~~~

## Structure and stack

| Path | Role |
|---|---|
| data/raw, data/synthetic, data/processed | Reserved imports, generated CSVs, validated exports |
| src/utils | Seeded NumPy simulator |
| src/preprocessing | pandas cleaning, validation, preferences, Matplotlib charts |
| src/recommendation | scikit-learn TF-IDF and SciPy sparse ranking |
| src/evaluation | Chronological benchmark |
| reports | Five PNG charts, preference table, evaluation CSV and terminal transcript |
| tests | pytest regression suite |
| docs | [Hinglish walkthrough](docs/PHASE_1_LEARNING.md) |
| config, models, notebooks | Reserved for configuration, model artifacts and experiments |
| main.py | Interactive console |

JupyterLab, ipykernel, joblib and seaborn are installed for exploration. The console builds profiles in memory.

## Synthetic data

Seed 7445 creates 5,000 unique titles across 10 balanced categories and 300 creator IDs. Each of 1,000 users views 50 distinct videos during 2025 UTC. Primary and secondary preferences bias selection and completion. Likes and shares become more likely with completion. A skip means less than 20% watched. All videos predate the simulation. Simulated preferences in synthetic_users.csv are never model inputs.

Exact duplicates are removed. Missing text becomes empty, categories default to Unknown and absent flags to zero. Invalid IDs, conflicting events, missing required fields, inconsistent durations and pre-upload events fail validation.

## Ranking and explanations

1. Lowercase title, description, category and tags. Remove punctuation and English stop words. Fit sublinear TF-IDF with L2 normalization.
2. Weight each event by completion fraction + 0.5 per like + 0.4 per share. Skips override this with -0.25 and dislikes with -1. Normalize the weighted sum of video vectors. The interest table separately normalizes nonnegative category totals.
3. Compute cosine scores with a sparse dot product. Only one catalogue-length score vector is materialized per query. Similar-video search excludes the seed. Personalized search excludes every seen item.
4. Select at most four per topic and seven per category in the first ten, backfilling if necessary. Topic is the second comma-separated tag in this simulation. Explain positive term contributions. Scores are similarities, not probabilities.
5. Guests or profiles without positive evidence use normalized total positive engagement. Unknown IDs produce a readable error.

## Measured evaluation

Fixed UTC boundary at 2025-10-01. Fit only on 37,475 earlier events and the catalogue available before the boundary. Of 12,525 later events, 6,485 were relevant. Relevance requires at least 75% completion, a like or a share, with no skip or dislike. Both methods exclude training history and rank the same available catalogue. Popularity ranks by positive training weight without diversification.

| Model | Users | Precision@10 | Recall@10 | NDCG@10 | Coverage |
|---|---:|---:|---:|---:|---:|
| Content + diversity limits | 1,000 | 0.026300 | 0.040971 | 0.046379 | 78.30% |
| Popularity | 1,000 | 0.001800 | 0.002947 | 0.002455 | 0.26% |

Precision divides hits by ten. Recall divides hits by unseen relevant items. NDCG uses binary gains discounted by log2(rank + 1) against the ideal top ten. These are user means over users with eligible positives. Coverage counts distinct recommended videos divided by eligible catalogue size.

## Limitations and roadmap

Templates repeat wording and the simulator explicitly rewards topic affinity. Unobserved items count as misses even if a user might enjoy them. Fixed history lengths and one time split simplify behaviour. Diversity limits were chosen after inspecting demo output, so this is an exploratory benchmark. It does not predict real engagement. Validate on independent data before deployment.

Phase 2 adds collaborative filtering. Future work includes calibrated hybrid weights, semantic embeddings, real CSV imports, event tracking, ranking evaluation, a FastAPI/PostgreSQL service, React analytics and Docker deployment.


