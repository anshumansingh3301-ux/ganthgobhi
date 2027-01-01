"""Optional local OAuth. The browser returns the authorization code to an authenticated session."""

import json
import os
import re
import secrets
import time
from datetime import date
from urllib.parse import urlencode

import httpx
from cryptography.fernet import Fernet
from fastapi import HTTPException
from sqlalchemy import delete, select

from .creator_schema import connections as c
from .studio_import import check, row_data


def env(p, k):
    return os.getenv("STUDIO_" + p.upper() + "_" + k, "")


def configured():
    return {
        p: bool(
            os.getenv("STUDIO_KEY")
            and env(p, "ID")
            and env(p, "SECRET")
            and (p == "YouTube" or re.fullmatch(r"v\d+\.\d+", env(p, "VERSION")))
        )
        for p in ("YouTube", "Instagram")
    }


def read(db, pid):
    return db.scalar(select(c.c.data).where(c.c.pid == pid)) or {}


def status(db, pid):
    r = read(db, pid)
    return dict(
        accounts=r.get("accounts", []),
        expires=r.get("expires"),
        expired=r.get("expires", 0) < time.time(),
        connected="token" in r,
    )


def call(url, token=None, **kw):
    for i in range(3):
        try:
            res = httpx.request(
                "GET" if token else "POST",
                url,
                headers={"Authorization": "Bearer " + token} if token else {},
                timeout=12,
                **kw,
            )
            if res.status_code == 429:
                raise HTTPException(429, "Provider quota reached. Retry later.")
            if res.status_code < 500:
                if res.is_success:
                    return res.json()
                raise HTTPException(
                    422,
                    "Provider rejected request. Check quota, permissions or reconnect.",
                )
        except httpx.TransportError:
            pass
        if not token:
            break
        time.sleep(2**i)
    raise HTTPException(503, "Provider unavailable")


def handle(db, pid, profile, b, save):
    p = profile["platform"]
    yt = p == "YouTube"
    op = b["op"]

    def replace(r):
        db.execute(delete(c).where(c.c.pid == pid))
        if r:
            db.execute(c.insert().values(pid=pid, data=r))

    if op == "disconnect":
        replace({})
        return dict(done=True)
    check(configured()[p], "Provider credentials unavailable")
    cipher = Fernet(os.environ["STUDIO_KEY"])
    client = dict(client_id=env(p, "ID"), client_secret=env(p, "SECRET"))
    redirect = env(p, "REDIRECT") or "http://127.0.0.1:5173/creator/import"
    endpoint = (
        "https://oauth2.googleapis.com/token"
        if yt
        else "https://api.instagram.com/oauth/access_token"
    )
    graph = "https://graph.instagram.com/" + env(p, "VERSION")
    r = read(db, pid)
    if op == "begin":
        state = secrets.token_urlsafe(32)
        replace(dict(state=state, until=time.time() + 600))
        url = (
            "https://accounts.google.com/o/oauth2/v2/auth"
            if yt
            else "https://www.instagram.com/oauth/authorize"
        )
        opts = (
            dict(
                scope="https://www.googleapis.com/auth/youtube.readonly https://www.googleapis.com/auth/yt-analytics.readonly",
                access_type="offline",
                prompt="select_account consent",
            )
            if yt
            else dict(
                scope="instagram_business_basic,instagram_business_manage_insights"
            )
        )
        return dict(
            url=url
            + "?"
            + urlencode(
                dict(
                    client_id=client["client_id"],
                    response_type="code",
                    redirect_uri=redirect,
                    state=state,
                    **opts,
                )
            )
        )
    if op == "finish":
        check(
            r.get("until", 0) > time.time()
            and secrets.compare_digest(r["state"], b["state"]),
            "Expired or mismatched authorization",
        )
        tok = call(
            endpoint,
            data=dict(
                **client,
                code=b["code"],
                grant_type="authorization_code",
                redirect_uri=redirect,
            ),
        )
        access = tok["access_token"]
        if yt:
            accounts = [
                dict(id=a["id"], name=a["snippet"]["title"])
                for a in call(
                    "https://www.googleapis.com/youtube/v3/channels",
                    access,
                    params=dict(mine="true", part="snippet", maxResults=50),
                )["items"]
            ]
        else:
            a = call(graph + "/me", access, params=dict(fields="id,username"))
            accounts = [dict(id=a["id"], name=a["username"])]
        check(accounts, "No authorized account")
        replace(
            dict(
                token=cipher.encrypt(json.dumps(tok).encode()).decode(),
                accounts=accounts,
                expires=time.time() + tok.get("expires_in", 3600) - 60,
            )
        )
        return dict(done=True)
    check(
        op == "sync" and b["account"] in [a["id"] for a in r.get("accounts", [])],
        "Select authorized account",
    )
    from .creator_schema import channels

    channel = db.scalar(select(channels.c.data).where(channels.c.pid == pid))
    check(
        channel.get("account", b["account"]) == b["account"],
        "Create a profile per channel",
    )
    db.execute(
        channels.update()
        .where(channels.c.pid == pid)
        .values(data=dict(channel, account=b["account"]))
    )
    tok = json.loads(cipher.decrypt(r["token"]))
    if r["expires"] < time.time():
        check(yt and tok.get("refresh_token"), "Access expired. Reconnect.")
        tok.update(
            call(
                endpoint,
                data=dict(
                    **client,
                    grant_type="refresh_token",
                    refresh_token=tok["refresh_token"],
                ),
            )
        )
        replace(
            dict(
                r,
                token=cipher.encrypt(json.dumps(tok).encode()).decode(),
                expires=time.time() + tok["expires_in"] - 60,
            )
        )
    access = tok["access_token"]
    rows = []
    if yt:
        check(
            date.fromisoformat(b["start"]) <= date.fromisoformat(b["end"]),
            "Select reporting dates",
        )
        data = call(
            "https://youtubeanalytics.googleapis.com/v2/reports",
            access,
            params=dict(
                ids="channel==" + b["account"],
                startDate=b["start"],
                endDate=b["end"],
                dimensions="video",
                metrics="views,estimatedMinutesWatched,likes,comments,shares",
                sort="-views",
                maxResults=50,
            ),
        )
        for row in data.get("rows", []):
            rows.append(
                row_data(
                    dict(
                        zip(
                            ["id", "views", "minutes", "likes", "comments", "shares"],
                            map(str, row),
                        )
                    ),
                    profile,
                    dict(start=b["start"], end=b["end"], format="Video"),
                )
            )
        if rows:
            titles = {
                v["id"]: v["snippet"]
                for v in call(
                    "https://www.googleapis.com/youtube/v3/videos",
                    access,
                    params=dict(part="snippet", id=",".join(r["id"] for r in rows)),
                )["items"]
            }
            for v in rows:
                v.update(
                    title=titles.get(v["id"], {}).get("title", v["id"]),
                    format="Unclassified",
                )
    else:
        for media in call(
            graph + "/me/media",
            access,
            params=dict(fields="id,caption,timestamp,media_product_type", limit=10),
        )["data"]:
            if media.get("media_product_type") != "REELS":
                continue
            d = call(
                graph + "/" + media["id"] + "/insights",
                access,
                params=dict(metric="views,reach,likes,comments,shares,saved"),
            )
            vals = {
                ("saves" if v["name"] == "saved" else v["name"]): str(
                    v["values"][0]["value"]
                )
                for v in d["data"]
                if v.get("values")
            }
            rows.append(
                row_data(
                    dict(
                        id=media["id"],
                        title=media.get("caption", ""),
                        published=media["timestamp"],
                        **vals,
                    ),
                    profile,
                    {},
                )
            )
    check(rows, "No supported data returned")
    return save(db, pid, rows, p + " API")
