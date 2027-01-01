"""Windows browser checks using two dedicated loopback ports and an isolated SQLite database."""

import json
import os
import secrets
import socket
import subprocess as sp
import sys
import tempfile
import time
from pathlib import Path

from backend.app.config import ROOT
from backend.app.database import connect, migrate
from backend.manage import provision


def wait(marker, process, port):
    for _ in range(400):
        if process.poll() is not None:
            raise RuntimeError("QA server failed to start")
        if marker.exists() and marker.stat().st_size:
            if json.loads(marker.read_text())["port"] != port:
                raise RuntimeError("QA port unavailable")
            return
        time.sleep(0.2)
    raise TimeoutError("QA readiness timeout")


def specs(restart: bool) -> list[str]:
    if os.getenv("RC_SHOW"):
        return ["landing.spec.ts"]
    if os.getenv("RC_SPEED"):
        return ["speed.spec.ts"]
    if os.getenv("RC_PRIVATE_ONLY"):
        return ["playable.spec.ts"]
    return ["playable.spec.ts", "speed.spec.ts"] if restart else []


def run():
    for port in (5188, 8018):
        with socket.socket() as check:
            check.bind(("127.0.0.1", port))
    root = ROOT / ".local/qa8"
    root.mkdir(parents=True, exist_ok=True)
    front = ROOT / "frontend"
    marker = root / "frontend.json"
    if marker.exists():
        raise RuntimeError("A QA preview is already running")
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        folder = Path(tmp)
        path = folder / "backend.json"
        url = "sqlite:///" + (folder / "test.sqlite").as_posix()
        env = dict(
            os.environ,
            RECMIND_DATABASE_URL=url,
            RECMIND_MEDIA_DIR=str(folder / "media"),
            RECMIND_LOGIN_RATE="300",
            RECMIND_RATE="4000",
            RECMIND_DEMO="false",
            RECMIND_SHOWCASE=os.getenv("RC_SHOW", "0"),
            RECMIND_SHOWCASE_ROOT=str(folder),
            RECMIND_LITE=os.getenv("RC_SHOW", "0"),
            RECMIND_SIGNING_KEY=secrets.token_urlsafe(48),
            RECMIND_ORIGINS='["http://127.0.0.1:5188"]',
        )
        engine = connect(url)
        email = "audit-" + secrets.token_hex(8) + "@example.com"
        password = secrets.token_urlsafe(24)
        try:
            migrate(engine)
            provision(engine, "admin", email, password)
        finally:
            engine.dispose()
        sample = folder / "original.mp4"
        sp.run(
            [
                "ffmpeg",
                "-loglevel",
                "error",
                "-f",
                "lavfi",
                "-i",
                "testsrc2=size=640x360:rate=24:duration=12",
                "-vcodec",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                str(sample),
            ],
            check=True,
        )
        viewer = secrets.token_hex(8) + "@example.com"
        viewer_pass = secrets.token_urlsafe(24)
        for restart in [False] if os.getenv("RC_SHOW") else [False, True]:
            processes = []
            try:
                for args, cwd, settings, file, port, field in [
                    (
                        [
                            sys.executable,
                            "-m",
                            "backend.run",
                            "--port",
                            "8018",
                            "--marker",
                            str(path),
                        ],
                        ROOT,
                        env,
                        path,
                        8018,
                        "instance",
                    ),
                    (
                        ["node", "server.mjs", "preview", "5188", "8018"],
                        front,
                        dict(os.environ, RM_TEST="1"),
                        marker,
                        5188,
                        "id",
                    ),
                ]:
                    proc = sp.Popen(
                        args,
                        cwd=cwd,
                        env=settings,
                        creationflags=getattr(sp, "CREATE_NO_WINDOW", 0),
                    )
                    processes.append((proc, file, field))
                    wait(file, proc, port)
                result = sp.call(
                    [
                        "node",
                        "node_modules/@playwright/test/cli.js",
                        "test",
                        *specs(restart),
                    ],
                    cwd=front,
                    env=dict(
                        os.environ,
                        RM_QA_ADMIN=email,
                        RM_QA_PASS=password,
                        RM_SAMPLE=str(sample),
                        RM_RESTART=str(int(restart)),
                        RM_VIEWER=viewer,
                        RM_VIEWER_PASS=viewer_pass,
                    ),
                )
            finally:
                for proc, file, field in reversed(processes):
                    if proc.poll() is None and file.exists():
                        instance = json.loads(file.read_text())[field]
                        file.with_name(instance + ".stop").touch()
                    proc.wait(timeout=60)
            if result:
                return result
        return 0


if __name__ == "__main__":
    sys.exit(run())
