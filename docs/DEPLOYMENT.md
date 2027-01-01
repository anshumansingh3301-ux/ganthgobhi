# Deployment notes • v1.0.0-rc.1

## Verified Windows route

Use [INSTALL.md](../INSTALL.md). The Python 3.11 CPU installation needs no NVIDIA hardware. Local default URLs are http://127.0.0.1:5173 and http://127.0.0.1:8000/docs. The launcher uses single-worker FastAPI and Vite preview. Readiness checks the DB. It does not wait for the first ranking request. Keep the launcher private.

## Linux host and Compose • configuration only

On a dedicated x86-64 Linux host with Docker Engine and the Compose plugin, extract the source and change into its root. Provide distinct high-entropy DB_PASSWORD and PG_ADMIN_PASSWORD values as hex, plus APP_KEY with at least 32 random characters, through a private environment or protected untracked file. Never paste docker compose config output into tickets. Run docker compose config --quiet, docker compose build, docker compose up -d and docker compose ps. Open http://127.0.0.1:8080 only on the server or via an authenticated SSH local forward. Check /api/v1/health/ready through the same origin. Stop with docker compose down. Preserve volumes.

The frontend build stage compiles TypeScript. Unprivileged Nginx serves the files and proxies API and WebSocket requests. Only the web port is published on loopback. Postgres 16 runs on the internal network. An initialization script creates the app role when the database volume is empty. App credentials grant schema ownership for migrations. Split out DDL rights before a serious deployment. Local media and model cache volumes persist separately. Use the database tools and a separate secured media snapshot. Back up before upgrades. PostgreSQL client tools are required on the maintenance host.

Compose waits on health checks. Verify schema revision, media writes and the first full feed after startup. Use docker compose -f compose.yaml -f compose.gpu.yaml up --build only with compatible NVIDIA drivers and a configured container runtime. CPU is the default. Redis is omitted because this build uses one worker. Shared cache and event infrastructure would be needed for multiple workers. Docker and Linux execution were not verified on the Windows release host.

A native Linux rehearsal can use python3.11 -m venv .venv, the CPU torch index and requirements.txt, npm ci and npm run build in frontend, then python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --no-access-log. Use a local reverse proxy with a matching trusted host, origin and WebSocket upgrade. Never change the listener to a public interface for convenience.

## CPU cloud demo design

A private Linux VM such as Lightsail is a candidate. No infrastructure was created and no price is assumed. Use a dedicated account and clean volume with no personal settings. Permit SSH only from the operator address, check both IPv4 and IPv6 firewall rules, keep app ports closed, forward through SSH and rehearse the full demo. Set RECMIND_SHOWCASE=true and RECMIND_LITE=1 on a native demo process. Compose as supplied is the private full app and does not set showcase mode. Use 2–4 vCPUs and 4–8 GB RAM as a starting estimate for Lite, measure RSS, cold start, p95 and swap before resizing. For public access complete SECURITY.md first. Include TLS termination, scoped cookies, origin and host validation, logging hygiene, abuse controls, backup rehearsal and a load test.

## Configuration

| Variable | Use |
|---|---|
| RECMIND_DATABASE_URL | Dedicated SQLite URL or postgresql+psycopg URL |
| RECMIND_RESTORE_URL | Separate clean restore target |
| RECMIND_SIGNING_KEY | At least 32 characters, random if omitted |
| RECMIND_ORIGINS | JSON array of exact authorized origins |
| RECMIND_MINUTES | Access lifetime, 15 default |
| RECMIND_RATE and RECMIND_LOGIN_RATE | Process-local request budgets |
| RECMIND_MAX_BYTES | Ordinary API body cap, 131072 default |
| RECMIND_MEDIA_DIR | Private FFmpeg output directory |
| RECMIND_SHOWCASE and RECMIND_SHOWCASE_ROOT | Isolated trial data directory and mode. Do not share the directory across instances |
| RECMIND_DEMO | Older provisioned demo accounts, separate from showcase |
| RECMIND_LITE | Process environment flag 1 for text hashing. Launcher selects by mode |
| STUDIO_KEY and STUDIO_* | Optional integration settings in OAUTH_SETUP.md |

## Rehearsal and CI

With the project environment active, run python -m backend.profile_rc from the root for the local timing probe. Run npm run unit and npm run build from frontend. Run python -m backend.browser_qa from root for Chrome. RC_SHOW=1 selects the isolated browser journey. Use clean separate PostgreSQL databases for RECMIND_TEST_PG, RECMIND_COPY_PG, RECMIND_ARCHIVE_PG and RECMIND_RESTORE_TEST_PG. Supply pg_dump and pg_restore on PATH. RECMIND_INTEGRATION=1 enables model tests. Run python -m pytest tests backend/tests. Without those flags relevant integration tests skip. CI portability runs a small CPU set. Manual workflow dispatch adds model and Chrome checks. PostgreSQL tests need a separate disposable service and are intentionally local for this RC.

References include [Compose readiness](https://docs.docker.com/compose/how-tos/startup-order/), [GPU reservations](https://docs.docker.com/compose/how-tos/gpu-support/), [GitHub Python workflows](https://docs.github.com/en/actions/tutorials/build-and-test-code/python) and [Lightsail firewall rules](https://docs.aws.amazon.com/lightsail/latest/userguide/amazon-lightsail-editing-firewall-rules.html).
