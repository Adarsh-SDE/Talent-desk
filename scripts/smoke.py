#!/usr/bin/env python3
"""Exercise the deployed HTTP API with disposable demo records."""

from __future__ import annotations

import json
import os
import sys
import time
import uuid
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


BASE = os.environ.get("API_BASE_URL", "http://localhost:8080/api").rstrip("/")
ROOT = Path(__file__).resolve().parents[1]


def provider_key_configured() -> bool:
    values: dict[str, str] = {}
    env_path = ROOT / ".env"
    if env_path.exists():
        for line in env_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                values[key.strip()] = value.strip().strip("\"'")
    key = os.getenv("GROQ_API_KEY") or os.getenv("GEMINI_API_KEY")
    key = key or values.get("GROQ_API_KEY") or values.get("GEMINI_API_KEY") or ""
    return bool(key and not key.lower().startswith(("your_", "replace", "dev-placeholder")))


def request(method: str, path: str, *, token: str | None = None,
            body: bytes | None = None, content_type: str | None = None,
            expected: int = 200) -> tuple[int, object]:
    headers: dict[str, str] = {"Accept": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if content_type:
        headers["Content-Type"] = content_type
    req = Request(BASE + path, data=body, headers=headers, method=method)
    try:
        with urlopen(req, timeout=45) as response:
            status, data = response.status, response.read()
    except HTTPError as error:
        status, data = error.code, error.read()
    except URLError as error:
        raise RuntimeError(f"Cannot reach {BASE}: {error}") from error
    try:
        result: object = json.loads(data) if data else None
    except (ValueError, UnicodeDecodeError):
        result = data.decode("utf-8", errors="replace")
    if status != expected:
        raise RuntimeError(f"{method} {path}: expected HTTP {expected}, got {status}: {result}")
    return status, result


def login(email: str, password: str) -> str:
    form = f"username={email}&password={password}".encode()
    _, payload = request("POST", "/auth/login", body=form,
                         content_type="application/x-www-form-urlencoded")
    assert isinstance(payload, dict) and payload.get("access_token"), "login response has no access_token"
    return str(payload["access_token"])


def main() -> int:
    recruiter = login(os.getenv("SMOKE_RECRUITER_EMAIL", "recruiter@talentdesk.dev"),
                      os.getenv("SMOKE_RECRUITER_PASSWORD", "Recruiter123!"))
    viewer = login(os.getenv("SMOKE_VIEWER_EMAIL", "viewer@talentdesk.dev"),
                   os.getenv("SMOKE_VIEWER_PASSWORD", "Viewer123!"))
    request("GET", "/health")
    request("GET", "/jobs", token=recruiter)
    request("GET", "/auth/me", token=viewer)
    request("POST", "/jobs", body=json.dumps({"title": "smoke unauth", "client_name": "QA"}).encode(),
            content_type="application/json", expected=401)
    print("PASS health, recruiter/viewer login, jobs read, unauthenticated write (401)")

    suffix = uuid.uuid4().hex[:8]
    job_id: str | None = None
    candidate_id: str | None = None
    document_id: str | None = None
    try:
        _, job = request("POST", "/jobs", token=recruiter,
                         body=json.dumps({"title": f"Smoke Test {suffix}", "client_name": "QA",
                                          "location": "Remote"}).encode(),
                         content_type="application/json", expected=201)
        assert isinstance(job, dict) and job.get("id")
        job_id = str(job["id"])
        candidate_body = {"job_id": job_id, "name": f"Smoke Candidate {suffix}",
                          "email": f"smoke-{suffix}@example.com", "phone": "+1 555 0100",
                          "current_ctc": 100000, "expected_ctc": 120000, "notice_days": 10,
                          "stage": "Applied"}
        _, candidate = request("POST", "/candidates", token=recruiter,
                                body=json.dumps(candidate_body).encode(),
                                content_type="application/json", expected=201)
        assert isinstance(candidate, dict) and candidate.get("id")
        candidate_id = str(candidate["id"])
        _, before = request("GET", f"/candidates/{candidate_id}/history", token=recruiter)
        _, moved = request("POST", f"/candidates/{candidate_id}/move-stage", token=recruiter,
                           body=json.dumps({"to_stage": "Screened"}).encode(),
                           content_type="application/json")
        assert isinstance(moved, dict) and moved.get("candidate", {}).get("stage") == "Screened"
        _, after = request("GET", f"/candidates/{candidate_id}/history", token=recruiter)
        before_items = before.get("items") if isinstance(before, dict) else None
        after_items = after.get("items") if isinstance(after, dict) else None
        assert isinstance(before_items, list) and isinstance(after_items, list) \
            and len(after_items) == len(before_items) + 1, (
                f"stage change should append one history item ({before} -> {after})"
        )
        request("POST", "/jobs", token=viewer,
                body=json.dumps({"title": f"Forbidden {suffix}", "client_name": "QA"}).encode(),
                content_type="application/json", expected=403)
        print("PASS job/candidate creation, stage movement/history, viewer write denied (403)")

        filename = f"smoke-{suffix}.txt"
        content = (f"TalentDesk smoke document {suffix}. Remote work policy permits two days per week. "
                   "This text is used only to verify upload ingestion and can be deleted.").encode()
        boundary = f"----TalentDesk{uuid.uuid4().hex}"
        multipart = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; "
                     f"filename=\"{filename}\"\r\nContent-Type: text/plain\r\n\r\n").encode()
        multipart += content + f"\r\n--{boundary}--\r\n".encode()
        _, doc = request("POST", "/documents", token=recruiter, body=multipart,
                         content_type=f"multipart/form-data; boundary={boundary}", expected=202)
        assert isinstance(doc, dict) and doc.get("id")
        document_id = str(doc["id"])
        deadline = time.monotonic() + 120
        while time.monotonic() < deadline:
            _, state = request("GET", f"/documents/{document_id}", token=recruiter)
            assert isinstance(state, dict)
            status = str(state.get("status", "")).lower()
            if status == "ready":
                break
            if status in {"failed", "error"}:
                raise RuntimeError(f"document ingestion failed: {state}")
            time.sleep(2)
        else:
            raise RuntimeError("document ingestion did not become ready within 120 seconds")
        print("PASS TXT upload returned 202 and reached ready")

        if provider_key_configured():
            for prompt, source_expected in (
                (f"How many candidates are in the Smoke Test {suffix} job?", False),
                (f"What does the smoke document {suffix} say about remote work?", True),
            ):
                _, answer = request("POST", "/chat", token=recruiter,
                                    body=json.dumps({"message": prompt, "stream": False}).encode(),
                                    content_type="application/json", expected=200)
                assert isinstance(answer, dict) and answer.get("answer"), f"chat returned no answer: {answer}"
                if source_expected:
                    assert answer.get("sources"), f"document answer did not cite a source: {answer}"
            print("PASS non-streaming database and document chat with source citation")
        else:
            print("SKIP chat assertions: GROQ_API_KEY and GEMINI_API_KEY are not configured")
    finally:
        if document_id:
            request("DELETE", f"/documents/{document_id}", token=recruiter, expected=204)
        if candidate_id:
            request("DELETE", f"/candidates/{candidate_id}", token=recruiter, expected=204)
        if job_id:
            request("DELETE", f"/jobs/{job_id}", token=recruiter, expected=204)
    print("PASS smoke resources cleaned up")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (AssertionError, RuntimeError) as error:
        print(f"FAIL {error}", file=sys.stderr)
        raise SystemExit(1) from error
