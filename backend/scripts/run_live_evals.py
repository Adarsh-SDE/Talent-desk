"""Run the ten documented eval prompts against a live TalentDesk API."""

from __future__ import annotations

import json
import os
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
CASES_PATH = ROOT / "evals" / "cases.json"
BASE = os.environ.get("EVAL_API_BASE_URL", "http://localhost:8080/api").rstrip("/")


def post(path: str, body: bytes, content_type: str, token: str | None = None) -> tuple[int, bytes]:
    headers = {"Content-Type": content_type, "Accept": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = Request(BASE + path, data=body, headers=headers, method="POST")
    try:
        with urlopen(request, timeout=90) as response:
            return response.status, response.read()
    except HTTPError as error:
        return error.code, error.read()
    except URLError as error:
        raise RuntimeError(f"Could not reach {BASE}: {error}") from error


def main() -> None:
    form = urlencode({
        "username": os.environ.get("EVAL_EMAIL", "recruiter@talentdesk.dev"),
        "password": os.environ.get("EVAL_PASSWORD", "Recruiter123!"),
    }).encode()
    status, response = post("/auth/login", form, "application/x-www-form-urlencoded")
    if status != 200:
        raise RuntimeError(f"Login failed with HTTP {status}: {response.decode(errors='replace')}")
    token = str(json.loads(response)["access_token"])

    cases = json.loads(CASES_PATH.read_text(encoding="utf-8"))
    failures = 0
    for case in cases:
        payload = json.dumps({"message": case["prompt"], "stream": False}).encode()
        status, response = post("/chat", payload, "application/json", token)
        raw = response.decode("utf-8", errors="replace")
        case["actual_answer"] = f"HTTP {status} {raw}"
        if status == 200:
            answer = json.loads(response)
            case["live_status"] = status
            case["live_diagnosis"] = (
                "API request completed; compare tool_calls and answer with the expected rubric."
            )
            if answer.get("answer"):
                case["actual_answer"] = answer["answer"]
        else:
            failures += 1
            try:
                error = json.loads(response).get("error", {})
                code = error.get("code", "unknown_error")
                message = error.get("message", "No error message")
            except (ValueError, AttributeError):
                code, message = "invalid_error_body", raw
            case["live_status"] = status
            case["live_diagnosis"] = f"{code}: {message}. Check provider key, model, and outbound access."
        print(f"{case['name']}: HTTP {status}; {case['live_diagnosis']}")

    CASES_PATH.write_text(json.dumps(cases, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Recorded {len(cases)} live outcomes in {CASES_PATH}; HTTP failures: {failures}.")


if __name__ == "__main__":
    main()
