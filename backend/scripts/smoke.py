"""Small end-to-end smoke check against a running API container."""

import json
import os
import sys
import time
import urllib.error
import urllib.request
from typing import Any
from urllib.parse import urlencode

BASE_URL = os.environ.get("API_BASE_URL", "http://localhost:8000").rstrip("/")
USERNAME = os.environ.get("SMOKE_USERNAME", "recruiter@talentdesk.dev")
PASSWORD = os.environ.get("SMOKE_PASSWORD", "Recruiter123!")


def request(
    method: str,
    path: str,
    payload: dict[str, Any] | None = None,
    token: str | None = None,
    form: dict[str, Any] | None = None,
) -> tuple[int, Any]:
    content_type = "application/x-www-form-urlencoded" if form is not None else "application/json"
    headers = {"Content-Type": content_type}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if form is not None:
        data = urlencode(form).encode()
    elif payload is not None:
        data = json.dumps(payload).encode()
    else:
        data = None
    req = urllib.request.Request(BASE_URL + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            body = response.read().decode()
            content_type = response.headers.get("content-type", "")
            parsed = json.loads(body) if "application/json" in content_type else body
            return response.status, parsed
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode()


def wait_for_health() -> bool:
    for _ in range(30):
        status, body = request("GET", "/api/health")
        if status == 200 and isinstance(body, dict) and body.get("status") == "ok":
            return True
        time.sleep(2)
    return False


def main() -> None:
    checks: dict[str, bool] = {"health": wait_for_health()}
    status, _ = request("GET", "/api/docs")
    checks["docs"] = status == 200
    status, spec = request("GET", "/api/openapi.json")
    paths = spec.get("paths", {}) if isinstance(spec, dict) else {}
    checks["openapi"] = status == 200 and all(
        path in paths for path in ("/api/chat", "/api/jobs", "/api/candidates")
    )
    chat_post = paths.get("/api/chat", {}).get("post", {})
    checks["chat_sse_documented"] = "text/event-stream" in (
        chat_post.get("responses", {}).get("200", {}).get("content", {})
    )
    status, login = request(
        "POST",
        "/api/auth/login",
        form={"username": USERNAME, "password": PASSWORD},
    )
    token = login.get("access_token") if isinstance(login, dict) else None
    checks["login"] = status == 200 and bool(token)
    if token:
        for name, path in (
            ("jobs", "/api/jobs"),
            ("candidates", "/api/candidates"),
            ("documents", "/api/documents"),
        ):
            status, body = request("GET", path, token=token)
            checks[name] = status == 200 and isinstance(body, dict) and "total" in body

    print(json.dumps({"base_url": BASE_URL, "checks": checks}, indent=2))
    if not all(checks.values()):
        raise SystemExit(1)


if __name__ == "__main__":
    sys.exit(main())
