"""One loopback worker. A per-launch marker lets only this process request shutdown."""

import argparse
import asyncio
import json
import os
import socket
from pathlib import Path

import uvicorn

from .app.config import HOME
from .app.schema import key


async def run(port, marker):
    marker = Path(marker)
    marker.parent.mkdir(parents=True, exist_ok=True)
    nonce = key()
    sock = socket.socket()
    try:
        sock.bind(("127.0.0.1", port))
    except OSError:
        sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    config = uvicorn.Config(
        "backend.app.main:app",
        host="127.0.0.1",
        port=port,
        workers=1,
        access_log=False,
        ws_max_size=8192,
        limit_concurrency=40,
        timeout_graceful_shutdown=10,
        proxy_headers=False,
        log_level="warning",
    )
    server = uvicorn.Server(config)
    stop = marker.with_name(nonce + ".stop")

    async def watch():
        while not server.started and not server.should_exit:
            await asyncio.sleep(0.1)
        if server.started:
            marker.write_text(
                json.dumps(dict(pid=os.getpid(), port=port, instance=nonce))
            )
        while not server.should_exit:
            if stop.exists():
                server.should_exit = True
            await asyncio.sleep(0.25)

    task = asyncio.create_task(watch())
    try:
        await server.serve(sockets=[sock])
    finally:
        task.cancel()
        sock.close()
        if marker.exists() and nonce in marker.read_text():
            marker.unlink()
        stop.unlink(missing_ok=True)
    if not server.started:
        raise SystemExit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--marker", default=str(HOME / "running.json"))
    args = parser.parse_args()
    asyncio.run(run(args.port, args.marker))
