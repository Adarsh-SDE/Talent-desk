"""Run deterministic assistant evals, or a live provider pass for manual review.

Mock mode scripts the tool calls so evaluation is offline, stable, and safe.
Live mode uses the configured LLM provider and still executes tools read-only.
"""

import argparse
import json
from pathlib import Path
from typing import Any

from app.core.errors import AppError
from app.db.models import Chunk, Document, User
from app.db.models.enums import DocumentStatus
from app.db.session import SessionLocal
from app.schemas.chat import ChatRequest
from app.seed import RECRUITER_EMAIL
from app.services import chat_service, chat_tools, embedding_service
from app.services.llm_service import AssistantTurn, LLMToolCall
from app.services.llm_service import get_client as default_get_client
from sqlalchemy import select
from sqlalchemy.orm import Session

EVAL_FILENAME = "eval-policy.txt"
EVAL_VECTOR = [0.5] * 384


class ScriptedLLM:
    """Return the case's tool calls once, then its expected answer."""

    def __init__(self, case: dict[str, Any]) -> None:
        self.case = case
        self.step = 0

    def complete(self, messages: object, tools: object) -> AssistantTurn:
        if self.step == 0:
            self.step += 1
            calls = tuple(
                LLMToolCall(
                    id=f"eval-{index}",
                    name=item["name"],
                    arguments=item["arguments"],
                )
                for index, item in enumerate(self.case["tool_calls"])
            )
            return AssistantTurn(text="", tool_calls=calls)
        return AssistantTurn(text=str(self.case["answer"]))

    def stream(self, messages: object) -> Any:
        yield str(self.case["answer"])


def _ensure_eval_document(db: Session) -> None:
    if db.scalar(select(Document).where(Document.filename == EVAL_FILENAME)) is not None:
        return
    recruiter = db.scalar(select(User).where(User.email == RECRUITER_EMAIL))
    if recruiter is None:
        raise RuntimeError("Seed the demo data before running evals")
    document = Document(
        filename=EVAL_FILENAME,
        stored_path="/tmp/eval-policy.txt",
        uploaded_by=recruiter.id,
        status=DocumentStatus.READY,
        page_count=1,
    )
    db.add(document)
    db.flush()
    db.add(
        Chunk(
            document_id=document.id,
            page=1,
            chunk_index=0,
            content="Employees may work remotely two days per week.",
            embedding=EVAL_VECTOR,
        )
    )
    db.commit()


def _run_case(case: dict[str, Any], ctx: chat_tools.ToolContext, mode: str) -> dict[str, Any]:
    if mode == "mock":
        scripted = ScriptedLLM(case)
        chat_service.get_client = lambda: scripted  # type: ignore[assignment]
    try:
        response = chat_service.chat(ChatRequest(message=str(case["prompt"])), ctx)
    except AppError as exc:
        return {"name": case["name"], "passed": False, "error": exc.message}
    finally:
        if mode == "mock":
            chat_service.get_client = default_get_client  # type: ignore[assignment]

    actual_tools = [call.name for call in response.tool_calls]
    expected_tools = [item["name"] for item in case["tool_calls"]]
    tool_errors = [call.result for call in response.tool_calls if "error" in call.result]
    phrase = str(case.get("answer_contains", "")).lower()
    passed = (
        actual_tools == expected_tools
        and not tool_errors
        and (not phrase or phrase in response.answer.lower())
    )
    return {
        "name": case["name"],
        "passed": passed,
        "expected_tools": expected_tools,
        "actual_tools": actual_tools,
        "answer": response.answer,
        "tool_errors": tool_errors,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("mock", "live"), default="mock")
    parser.add_argument("--output", type=Path, help="Optional JSON report path")
    args = parser.parse_args()

    cases_path = Path(__file__).resolve().parents[1] / "evals" / "cases.json"
    cases = json.loads(cases_path.read_text(encoding="utf-8"))
    embedding_service.embed = lambda texts: [EVAL_VECTOR for _ in texts]  # type: ignore[assignment]

    with SessionLocal() as db:
        _ensure_eval_document(db)
        recruiter = db.scalar(select(User).where(User.email == RECRUITER_EMAIL))
        if recruiter is None:
            raise RuntimeError("Seed the demo data before running evals")
        ctx = chat_tools.ToolContext(user_id=recruiter.id, role=recruiter.role)
        results = [_run_case(case, ctx, args.mode) for case in cases]

    report = {
        "mode": args.mode,
        "passed": sum(1 for item in results if item["passed"]),
        "total": len(results),
        "results": results,
    }
    payload = json.dumps(report, indent=2)
    print(payload)
    if args.output is not None:
        args.output.write_text(payload + "\n", encoding="utf-8")
    if report["passed"] != report["total"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
