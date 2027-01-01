"""Export a secret-free Postman collection and live OpenAPI contract."""

import json

from .app.config import ROOT
from .app.main import app

OUT = ROOT / "reports"


def export():
    spec = app.openapi()
    (OUT / "phase_7_openapi.json").write_text(
        json.dumps(spec, indent=2), encoding="utf8"
    )
    postman = {
        "info": {
            "name": "GanthGobhi local v1",
            "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json",
        },
        "variable": [
            {"key": k, "value": v}
            for k, v in {
                "baseUrl": "http://127.0.0.1:8000",
                "accessToken": "",
                "refreshToken": "",
                "email": "",
                "password": "",
                "sessionId": "",
                "accountId": "",
                "newPassword": "",
            }.items()
        ],
        "item": [],
    }
    examples = {
        "Registration": {
            "email": "{{email}}",
            "password": "{{password}}",
            "name": "Demo",
        },
        "Login": {"email": "{{email}}", "password": "{{password}}"},
        "Rotate": {"refresh_token": "{{refreshToken}}"},
        "Name": {"name": "Demo"},
        "Change": {"current": "{{password}}", "new": "{{newPassword}}"},
        "Activation": {"model": "optimized"},
        "Close": {"session_id": "{{sessionId}}"},
        "Remove": {"confirmation": "DELETE {{accountId}}", "password": "{{password}}"},
        "Preferences": {"categories": ["Gaming"]},
        "Action": {"video_id": "V0001"},
        "Event": {"kind": "watch", "video_id": "V0001", "seconds": 5},
        "Experiment": {"seed": 603, "control": "optimized"},
    }
    examples["Batch"] = {"events": [examples["Event"]]}
    index = []
    for path, methods in spec["paths"].items():
        for method, op in methods.items():
            url = path.replace("{video_id}", "V0001").replace("{creator_id}", "C010")
            if any(i["name"] == "q" for i in op.get("parameters", [])):
                url += "?q=Gaming"
            request = {
                "method": method.upper(),
                "url": "{{baseUrl}}" + url,
                "description": op.get("description", op["summary"]),
            }
            if op.get("security"):
                request["auth"] = {
                    "type": "bearer",
                    "bearer": [
                        {"key": "token", "value": "{{accessToken}}", "type": "string"}
                    ],
                }
            if "requestBody" in op:
                schema = op["requestBody"]["content"]["application/json"]["schema"][
                    "$ref"
                ].split("/")[-1]
                obj = examples[schema]
                if path.endswith("/watch"):
                    obj = dict(obj, seconds=5)
                request["body"] = {
                    "mode": "raw",
                    "raw": json.dumps(obj),
                    "options": {"raw": {"language": "json"}},
                }
            postman["item"].append({"name": op["summary"], "request": request})
            access = (
                "admin"
                if "/admin/" in path
                else "bearer"
                if op.get("security")
                else "public"
            )
            index.append(f"| {method.upper()} | {path} | {access} |")
    (OUT / "phase_7_postman.json").write_text(
        json.dumps(postman, indent=2), encoding="utf8"
    )
    return index


if __name__ == "__main__":
    print(len(export()))
