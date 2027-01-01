# RC1 engineering evidence

## Scope and feature inventory

| Capability | Classification | Evidence or gap |
|---|---|---|
| Full app, landing page, hero interactions and mobile layouts | Implemented and verified | Local Chrome, 360/390/1440 landing checks and existing responsive suite |
| Login, rotation, logout, admin roles and account separation | Implemented and verified | Temporary API accounts, origin checks and browser tests |
| TF-IDF, user/item KNN, implicit ALS, reciprocal rank fusion, hybrid weights | Implemented and verified | Unit tests and stored offline evaluations |
| MiniLM and multilingual search | Implemented and verified | Fresh CPU weights and existing CUDA stack. Checksums and 384-dimensional vectors tested |
| LambdaMART, bandits, drift and diversity experiments | Experimental | Offline signals, no live product lift established |
| Session updates, explanations, playground and WebSocket fallback | Implemented and verified | Browser journeys, simulated server unavailability and API checks |
| MP4 and WebM, private range playback | Implemented and verified | Isolated generated clips, Chrome MP4 playback and API byte checks |
| Creator Studio CSV/XLSX, analytics, experiments, calendar, reports | Implemented and verified | Synthetic fixtures, PDF generation, import conflicts and rollback tests |
| Live YouTube and Instagram sync | Pending authorization | Mock HTTP connectors only |
| Full external export compatibility | Implemented but partially verified | Mapping and first-sheet values only, 5 MiB and 5,000 rows |
| SQLite and PostgreSQL schema and backups | Implemented and verified | Revision 0003, disposable PostgreSQL 16.2 and native SQLite backup tests |
| Windows demo and reset | Implemented and verified | Dedicated profile store and ephemeral trials. Lite uses hashed text |
| GPU reinstall, physical phones, Linux service | Implemented but partially verified | Existing CUDA stack tested. Mobile checks use Chromium emulation |
| Docker CPU and GPU execution | Blocked by environment | CLI unavailable. YAML parsing only |
| Hosted CI and public networking | Pending development | Workflow files local only. No push, account creation or hosting |
| Multi-worker coordination, production rate controls, scale tests | Pending development | Single process, no concurrency qualification |

## Audit decisions

The legacy demo flag provisions accounts and is distinct from showcase mode. The packaged demo uses its own store. The normal demo path stays compatible. Private uploads require personal login. A stale OpenAPI description and obsolete version were updated. The frontend schema was regenerated. The previous environment freeze included notebook tools, terminals, Windows-only packages and duplicated HTTP clients. The RC uses an application lock plus a separate reduced Lite set. The older terminal workflows, frozen SQL revisions and phase reports remain reference material. Shared data parsing logic lives on the backend. Legacy phase-specific evaluation code intentionally retains separate protocols. Studio and simulator exports have different schemas. Potential duplication remains in dashboard rendering, report definitions and authentication adapters. No automated tool can prove every possible control is functional. Exercised navigation and controls are documented in the Playwright tests.

Reproducible issues corrected during RC verification include a missing legacy encoder flag on the simulated CUDA memory-pressure path, excessive overview payloads, stale API metadata, a missing phase 2 ranking configuration in the first lightweight archive and a mobile hero label overlap. An early bootstrap attempted a download before the requests dependency was ready. The final clean checks use a separate Python environment, fresh downloads and a separate database. No user account database was restored over or exported.

## Local measurements

The same Windows checkout ran backend.profile_rc before and after, on separate temporary SQLite stores. Times are milliseconds. Startup includes imports, application creation and seed migration through TestClient. There is no network hop. The first feed used locally available weights and catalogue vectors. English semantic repeats reuse the same query. Single cold samples and concurrent installation activity make cold comparisons noisy. These figures are not a service-level guarantee.

| Probe | Before | After |
|---|---:|---:|
| Initialization | 5188.69 | 5991.20 |
| DB-backed readiness, median of 15 | 4.274 | 4.683 |
| First feed | 3205.432 | 3614.718 |
| Warm feed, median of 9 | 6.340 | 7.105 |
| First semantic search | 9163.853 | 12844.635 |
| Repeated semantic search, median of 9 | 18.362 | 12.687 |
| Two-row CSV commit | 20.204 | 19.734 |
| 100-item Studio overview, median of 7 | 56.821 | 31.023 |
| Serialized overview bytes | 395850 | 84963 |
| PDF generation, median of 5 | 30.798 | 26.262 |
| Process CPU, one core = 100% | 87.1% | 76.7% |
| Process RSS at end, MiB | 1362.45 | 1357.70 |
| PyTorch peak allocated GPU MiB | 95.83 | 95.83 |

The overview skips retention rows and unrelated workspace records when the client requests its view. This reduced serialized JSON by about 78.5%. A 32-entry digest-keyed, 30-second reuse window reduced repeat English search costs in this run. First-load results were slower, including a new integrity check on cached weights. Multilingual searches are separate. Model loading remains lazy and could benefit from an explicit warm-up in a controlled deployment. The client uses route chunks, TanStack Query, paginated tables and image thumbnails. Pagination still happens in the browser for large Studio tables. Initial Chrome navigation until the landing heading was visible was 1,086 ms in one full-app sample. Entry JS was 469.84 kB before and 470.54 kB after, 154.35 kB gzip after. No bundle-size improvement is claimed.

## Test evidence

139 Python tests on the existing CUDA-capable environment passed after the fix, with 13 warnings. A clean CPU run passed 139 with 14 warnings. No skipped tests in those full runs. Three frontend unit tests, TypeScript compilation, Vite build, 11 full Playwright journeys and one separate showcase journey passed. Browser output includes intentional 503s in the failure recovery test and a terminal colour warning. Warnings are retained in the release evidence. CPU checks used fresh model downloads. No hosted CI, Docker runtime or paid platform was exercised. Read SECURITY.md, BACKUPS.md and MODELS_RC.md before a deployment decision.

Local use, educational demos and a technical portfolio are supported. The source can be reviewed for a future GitHub release after owner and rights review. Public demo deployment requires environmental testing and security controls. Commercial use needs further validation, rights review and operations engineering.
