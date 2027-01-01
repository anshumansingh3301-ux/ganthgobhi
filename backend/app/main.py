"""Loopback FastAPI application factory."""

import asyncio
import json
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.concurrency import run_in_threadpool
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from starlette.exceptions import HTTPException as StarError
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import activity, auth, browser, lab, media, routes, studio
from . import schema as t
from .config import V1, Settings
from .database import connect, migrate
from .serving import Serving

log = logging.getLogger("recmind")


def failure(request, code, msg):
    rid = request.state.rid
    return JSONResponse(
        {"error": {"status": code, "message": msg}, "request_id": rid},
        status_code=code,
        headers={"X-Request-ID": rid, "Cache-Control": "no-store"},
    )


def factory(settings=None):
    cfg = settings or Settings()

    @asynccontextmanager
    async def lifespan(app):
        engine = connect(cfg.database_url.get_secret_value())
        app.state.engine = engine
        try:
            await run_in_threadpool(migrate, engine)
            yield
        finally:
            engine.dispose()

    app = FastAPI(
        title="GanthGobhi – Hybrid Video Recommendation System",
        version="1.0.0-rc.4",
        lifespan=lifespan,
        description="Synthetic simulator and account-scoped playable recommendations. Register, login, then paste access_token into Authorize. Private media supports range playback. "
        "Send event_id for safe retries. Feed cursors expire after ten minutes or feedback.",
        responses={
            code: {
                "description": name,
                "content": {
                    "application/json": {
                        "example": {
                            "request_id": "example",
                            "error": {"status": code, "message": name},
                        }
                    }
                },
            }
            for code, name in [
                (401, "Authentication required"),
                (403, "Forbidden"),
                (404, "Missing resource"),
                (409, "Conflict"),
                (413, "Request too large"),
                (422, "Invalid input"),
                (429, "Rate limit reached"),
                (503, "Unavailable"),
            ]
        },
    )
    app.state.cfg = cfg
    app.state.media_dir = cfg.media_dir
    app.state.ml = Serving()
    app.state.limiter = auth.Limiter()

    @app.middleware("http")
    async def guard(request: Request, call_next):
        request.state.rid = t.key()
        try:
            app.state.limiter.check(("all", request.client.host), cfg.rate)
            path=request.url.path.removeprefix(V1)
            if cfg.showcase and (path.startswith(("/admin","/auth/","/browser/login","/media/import")) or path.endswith(("/oauth","/import")) or (path=="/studio" and request.method=="POST") or (path.startswith("/studio/") and path.count("/")==2 and request.method=="DELETE")):
                return failure(request,403,"Disabled in isolated showcase")
            if request.headers.get("content-encoding", "identity") != "identity":
                return failure(request, 415, "Encoding unsupported")
            limit = (
                8 * 1024**2
                if request.url.path.startswith(V1 + "/studio/")
                else cfg.max_bytes
            )
            length = request.headers.get("content-length", "0")
            upload = (
                request.method == "POST" and request.url.path == V1 + "/media/import"
            )
            if (
                not length.isdecimal()
                or len(length) > 10
                or int(length) > (media.LIMIT if upload else limit)
            ):
                return failure(request, 413, "Request too large")
            if upload:
                resp = await call_next(request)
                resp.headers["X-Request-ID"] = request.state.rid
                return resp
            body = bytearray()
            async for block in request.stream():
                if len(body) + len(block) > limit:
                    return failure(request, 413, "Request too large")
                body.extend(block)
            request._body = bytes(body)
            resp = await call_next(request)
            if resp.status_code < 300:
                for path in getattr(request.state, "cleanup", []):
                    try:
                        path.unlink(missing_ok=True)
                    except OSError:
                        log.warning("File cleanup deferred")
            resp.headers["X-Request-ID"] = request.state.rid
            resp.headers["Cache-Control"] = "no-store"
            log.info(
                json.dumps(
                    dict(
                        id=request.state.rid,
                        status=resp.status_code,
                        method=request.method,
                    )
                )
            )
            return resp
        except StarError as exc:
            return failure(request, exc.status_code, str(exc.detail))
        except Exception as exc:
            log.error("request_id=%s type=%s", request.state.rid, type(exc).__name__)
            return failure(request, 500, "Internal error")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.origins,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "PUT"],
        allow_headers=["Authorization", "Content-Type"],
        expose_headers=["X-Request-ID"],
    )
    app.add_middleware(
        TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"]
    )

    @app.exception_handler(StarError)
    async def handled(request, exc):
        return failure(request, exc.status_code, str(exc.detail))

    @app.exception_handler(RequestValidationError)
    async def invalid(request, exc):
        return failure(request, 422, "Invalid request fields")

    @app.exception_handler(SQLAlchemyError)
    async def database_error(request, exc):
        return (
            failure(request, 409, "Database conflict")
            if isinstance(exc, IntegrityError)
            else failure(request, 503, "Database unavailable")
        )

    for module in (auth, activity, routes, media, browser, lab, studio):
        app.include_router(module.router)

    @app.get(V1+"/mode")
    def mode():
        import os
        return {"showcase":cfg.showcase,"lite":os.getenv("RECMIND_LITE")=="1"}

    @app.get("/", include_in_schema=False)
    @app.get(V1 + "/health", tags=["System"])
    @app.get(V1 + "/health/live", tags=["System"])
    def health() -> dict:
        return {"service": "GanthGobhi", "status": "live", "docs": "/docs"}

    @app.get(V1 + "/health/ready", tags=["System"])
    def ready() -> dict:
        with app.state.engine.connect() as db:
            if not db.scalar(select(t.videos.c.id).limit(1)):
                raise HTTPException(503, "Empty catalogue")
        return {
            "status": "ready",
            "database": app.state.engine.dialect.name,
            "model_loaded": app.state.ml.snapshot is not None,
        }

    def changes(raw):
        with app.state.engine.connect() as db:
            u = auth.identify(db, cfg, raw)
            return (
                u.rev,
                activity.active(db, u.id),
                app.state.ml.jobs if u.role == "admin" else None,
                app.state.ml.default,
            )

    @app.websocket(V1 + "/ws")
    async def stream(ws: WebSocket):
        if ws.headers.get("origin") and ws.headers["origin"] not in cfg.origins:
            await ws.close(code=4403)
            return
        await ws.accept()
        try:
            app.state.limiter.check(("ws", ws.client.host), cfg.login_rate)
            data = await asyncio.wait_for(ws.receive_json(), 5)
            if not isinstance(data, dict) or not isinstance(
                data.get("access_token"), str
            ):
                raise ValueError()
            raw = data["access_token"]
            before = None
            while True:
                live = await run_in_threadpool(changes, raw)
                kinds = []
                if before is None:
                    kinds.append("connected")
                elif before[0] != live[0]:
                    kinds.extend(["profile", "interests", "recommendations"])
                if before and live[1] != before[1]:
                    kinds.append("session")
                if live[2] and (not before or live[2] != before[2]):
                    kinds.append("training")
                if before and live[3] != before[3]:
                    kinds.append("recommendations")
                if kinds:
                    await ws.send_json(
                        dict(
                            types=kinds,
                            revision=live[0],
                            session_id=live[1],
                            model=live[3],
                            **({"training": live[2]} if live[2] else {}),
                        )
                    )
                before = live
                try:
                    message = await asyncio.wait_for(ws.receive(), 0.5)
                    if message["type"] == "websocket.disconnect":
                        return
                    await asyncio.sleep(0.2)
                except asyncio.TimeoutError:
                    pass
        except WebSocketDisconnect:
            return
        except (HTTPException, ValueError, KeyError, asyncio.TimeoutError):
            await ws.close(code=4401)

    original = app.openapi

    def describe():
        spec = original()
        for path, methods in spec["paths"].items():
            for op in methods.values():
                op.setdefault(
                    "description",
                    op["summary"]
                    + ". "
                    + (
                        "Bearer authentication required."
                        if op.get("security")
                        else "Local endpoint."
                    ),
                )
        components = spec["components"]["schemas"]
        components["Event"]["example"] = {
            "kind": "watch",
            "video_id": "V0001",
            "seconds": 5,
            "event_id": "client-001",
        }
        components["Registration"]["example"] = {
            "name": "Trial",
            "email": "trial@example.com",
            "password": "<enter unique password>",
        }
        from .config import ROOT

        sample = ROOT / "reports/phase_7_sample.json"
        if sample.exists():
            components["Feed"]["example"] = json.loads(sample.read_text())
        return spec

    app.openapi = describe
    return app


app = factory()
