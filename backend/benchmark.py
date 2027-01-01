"""Controlled loopback HTTP workload against a temporary process and database."""

import asyncio
import json
import os
import secrets
import subprocess as sp
import sys
import tempfile
import time
from pathlib import Path

import httpx
import numpy as np
import pandas as pd
import psutil

from .app.config import ROOT

OUT = ROOT / "reports"


def gpu():
    try:
        return int(
            sp.check_output(
                [
                    "nvidia-smi",
                    "--query-gpu=memory.used",
                    "--format=csv,noheader,nounits",
                ],
                timeout=5,
            ).splitlines()[0]
        )
    except (OSError, ValueError, sp.SubprocessError):
        return None


async def exercise(info):
    proc = psutil.Process(info["pid"])
    records = []
    async with httpx.AsyncClient(
        base_url="http://127.0.0.1:" + str(info["port"]) + "/api/v1/",
        timeout=90,
        trust_env=False,
    ) as client:
        users = []
        for i in range(10):
            login = dict(
                email=f"load{i}@example.com", password=secrets.token_urlsafe(24)
            )
            (
                await client.post("auth/register", json=dict(login, name="Load"))
            ).raise_for_status()
            token = (
                (await client.post("auth/login", json=login))
                .raise_for_status()
                .json()["access_token"]
            )
            h = {"Authorization": "Bearer " + token}
            users.append(h)
            (
                await client.post(
                    "interactions/like", headers=h, json=dict(video_id=f"V{i + 1:04}")
                )
            ).raise_for_status()

        async def run(n, cycles, kind):
            times = []
            errors = []
            before = gpu()

            async def worker(h):
                for i in range(cycles):
                    clock = time.perf_counter()
                    try:
                        r = await client.get("recommendations/feed", headers=h)
                        if r.status_code != 200 or len(r.json()["items"]) != 10:
                            errors.append(r.status_code)
                    except httpx.HTTPError:
                        errors.append(0)
                    times.append(1000 * (time.perf_counter() - clock))

            cpu = proc.cpu_times()
            start = time.perf_counter()
            await asyncio.gather(*(worker(h) for h in users[:n]))
            elapsed = time.perf_counter() - start
            after = proc.cpu_times()
            p50, p95, p99 = np.percentile(times, [50, 95, 99])
            records.append(
                dict(
                    stage=kind,
                    clients=n,
                    requests=len(times),
                    mean_ms=np.mean(times),
                    p50_ms=p50,
                    p95_ms=p95,
                    p99_ms=p99,
                    rps=len(times) / elapsed,
                    errors=len(errors),
                    error_pct=100 * len(errors) / len(times),
                    cpu_pct=100
                    * (after.user + after.system - cpu.user - cpu.system)
                    / elapsed
                    / psutil.cpu_count(),
                    rss_MiB=proc.memory_info().rss / 2**20,
                    gpu_before_MiB=before,
                    gpu_after_MiB=gpu(),
                )
            )
            print(kind, n, records[-1]["mean_ms"], len(errors), flush=True)

        await run(1, 1, "cold_model")
        for n in [1, 5, 10]:
            if psutil.virtual_memory().available < 2 * 2**30 or records[-1]["errors"]:
                break
            for h in users[:n]:
                (await client.get("recommendations/feed", headers=h)).raise_for_status()
            await run(n, 20, "warm_cache")
        df = pd.DataFrame(records)
        df.to_csv(OUT / "phase_7_benchmark.csv", index=False)
        ex = (
            (await client.get("recommendations/feed?limit=1", headers=users[0]))
            .raise_for_status()
            .json()
        )
        (OUT / "phase_7_sample.json").write_text(json.dumps(ex, indent=2))
        if df.errors.sum() or len(df) != 4:
            raise RuntimeError("Workload incomplete")


def run():
    with tempfile.TemporaryDirectory() as d:
        marker = Path(d) / "running.json"
        env = dict(
            os.environ,
            RECMIND_DATABASE_URL="sqlite:///" + (Path(d) / "load.sqlite").as_posix(),
            RECMIND_LOGIN_RATE="100",
            RECMIND_RATE="2000",
            RECMIND_SIGNING_KEY=secrets.token_urlsafe(48),
        )
        p = sp.Popen(
            [
                sys.executable,
                "-m",
                "backend.run",
                "--marker",
                str(marker),
                "--port",
                "0",
            ],
            env=env,
        )
        try:
            for _ in range(600):
                if p.poll() is not None:
                    raise RuntimeError("Startup failed")
                if marker.exists() and marker.stat().st_size:
                    break
                time.sleep(0.2)
            asyncio.run(exercise(json.loads(marker.read_text())))
        finally:
            if marker.exists():
                marker.with_name(
                    json.loads(marker.read_text())["instance"] + ".stop"
                ).touch()
            p.wait(timeout=45)


if __name__ == "__main__":
    run()
