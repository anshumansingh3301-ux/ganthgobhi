<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="brand/horizontal-dark.svg">
    <img src="brand/horizontal-light.svg" width="390" alt="GanthGobhi">
  </picture>
</p>

# GanthGobhi – Hybrid Video Recommendation System

**Discover What You Love.** GanthGobhi is a personalized video discovery platform powered by a hybrid recommendation system and user behavior analytics. Explore a synthetic catalogue, see why a video ranked highly, or build a playable feed from your own library.

[RC4 pre-release](https://github.com/anshumansingh3301-ux/ganthgobhi/releases/tag/v1.0.0-RC4) · [Installation](INSTALL.md) · [User guide](docs/USER_GUIDE.md) · [Engineering notes](ENGINEERING.md) · [Technical report](portfolio/Technical-report.pdf)

![Landing page with discovery and creator tools](screenshots/landing-1440.png)

## Take a tour

- **Synthetic Simulator** — Explore 5,000 catalogue entries. Change ranking weights in the Algorithm Playground and compare recommendations.
- **Personal Video Library** — Import authorized MP4 or WebM files, search metadata and find similar playable videos.
- **Personalized Playable Feed** — Choose interests, watch a clip, like or skip it, then refresh the feed to see how the ranking changes.
- **Creator Studio** — Import [YouTube](examples/YouTube.csv) or [Instagram](examples/Instagram.csv) exports, compare retention and topic performance, and create PDF or CSV reports.

| Personalized feed | Algorithm Playground |
| --- | --- |
| ![Ranked playable videos](screenshots/personalized-feed.png) | ![Interactive ranking weights](screenshots/lab.png) |

![Creator Studio analytics dashboard](screenshots/studio.png)

[Mobile home](screenshots/mobile-home.png) · [Mobile Studio](screenshots/mobile-studio.png) · [Sign in](screenshots/login.png)

## How recommendations work

| Stage | Synthetic simulator | Private playable feed |
| --- | --- | --- |
| Candidate retrieval | TF-IDF, MiniLM embeddings, user and item neighbors, implicit ALS | Account-scoped TF-IDF and multilingual semantic retrieval |
| Personalization | Hybrid score blending, rank fusion and time-aware profiles | Initial interests, creator and category preferences, watch history, skips, likes and dislikes |
| Selection | Configurable diversity and ranking explanations | Recent interests, watch coverage, diversity and similar videos |

Private libraries stay separate. The playable feed uses content and behavior signals without manufacturing collaborative events. Playback measures unique timeline coverage separately from elapsed watch time, so replays and speed changes do not inflate completion.

**Offline evaluation.** On a 400-user synthetic holdout, experimental LightGBM LambdaMART scored 0.08317 NDCG@10 versus 0.07927 for the default optimized hybrid. Catalogue coverage fell from 43.72% to 33.78%. The paired confidence interval for the ranking difference includes zero. [Evaluation protocol and limitations](docs/MODELS_RC.md)

## System architecture

~~~mermaid
flowchart TD
  UI[React web app] -->|HTTP and WebSocket| API[FastAPI]
  API --> A[Authentication and history]
  A --> DB[(SQLite or PostgreSQL)]
  API --> R[Recommendation service]
  R --> S[Synthetic simulator]
  S --> H[Collaborative and content models]
  R --> P[Private library ranking]
  P --> I[Per-account text and embedding index]
  API --> M[Local media and FFmpeg]
  M --> I
  A --> P
  API --> C[Creator Studio]
  C --> DB
  C --> E[Analytics import and report export]
~~~

## Technology stack

| Layer | Tools |
| --- | --- |
| Web | React, TypeScript, Vite, Zustand, Recharts |
| API and data | Python 3.11, FastAPI, SQLAlchemy, Alembic, SQLite, PostgreSQL |
| Recommendations | NumPy, pandas, SciPy, scikit-learn, PyTorch, Sentence Transformers, LightGBM |
| Media and testing | FFmpeg, FFprobe, pytest, Vitest, React Testing Library, Playwright |

## Run locally on Windows

Install Git, Python 3.11 x64 with the Python launcher, Node.js 24 with npm, FFmpeg and FFprobe. Put them on PATH. The first installation downloads dependencies and pinned embedding models. A CPU is sufficient.

~~~powershell
git clone https://github.com/anshumansingh3301-ux/ganthgobhi.git
cd ganthgobhi
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\INSTALL.ps1
.\START_GANTHGOBHI.bat
~~~

Open [the local app](http://127.0.0.1:5173/) and choose **Explore Demo**. In Creator Studio, select **Load four demo channels**. Register a local account for persistent private imports. Stop the services with `.\STOP_GANTHGOBHI.bat`.

SQLite is the default. See [PostgreSQL setup](docs/POSTGRESQL_SETUP.md), [API docs](http://127.0.0.1:8000/docs) and [security guidance](SECURITY.md). Keep local secrets outside Git. Legacy RECMIND environment names remain supported. Only the generated Mandelbrot clip is included as sample footage.

## Verified RC4 results

Local Windows release checks on the RC4 source before publication. GitHub Actions is inactive in this snapshot. These results come from local runs.

| Check | Observed result |
| --- | --- |
| Python regression suite | 158 passed, 13 warnings |
| Frontend | 14 Vitest and 3 Node tests passed |
| Playwright | 13 browser journeys and 2 restart checks passed |
| Lite demo | 1 passed on rerun after an initial timeout |
| Production build | TypeScript and Vite passed |
| Extracted RC4 startup | Readiness returned ready and frontend returned HTTP 200 using an existing Python environment |

For a quick source check after installation, run `.\.venv\Scripts\python.exe tools/check_release.py`. See the [inactive verification template](docs/verify.yml) for the portable test subset. The public snapshot omits local account screenshots and a regenerable serialized ALS demo artifact.

## Future improvements

- Measure how ranking quality and diversity change over longer, consented evaluation sessions.
- Benchmark indexing latency and memory use with larger private libraries.
- Extend automated accessibility checks across mobile and keyboard navigation.

[Contributing](CONTRIBUTING.md) · [Dependency and asset provenance](docs/LICENSES.md) · [Changelog](CHANGELOG.md)
