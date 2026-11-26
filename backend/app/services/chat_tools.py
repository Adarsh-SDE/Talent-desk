"""Typed, read-only tools exposed to the chat model.

Every tool validates structured arguments, checks its caller context, and queries
through the separate SELECT-only database session. No tool accepts SQL or
free-form database filters.
"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import AppError
from app.db.models.enums import CandidateStage, JobStatus, UserRole
from app.db.session import tools_session
from app.repositories import candidate_repo, tool_repo
from app.schemas.candidate import CandidateResponse, StageEventResponse
from app.schemas.chat import Source, ToolCallRecord
from app.services import embedding_service, job_service
from app.services.llm_service import LLMToolCall

READ_ROLES = frozenset({UserRole.RECRUITER, UserRole.VIEWER})


@dataclass(frozen=True, slots=True)
class ToolContext:
    user_id: int
    role: UserRole


class _Args(BaseModel):
    model_config = ConfigDict(extra="forbid")


class JobSummaryArgs(_Args):
    status: JobStatus | None = None


class CandidateListArgs(_Args):
    job_id: int | None = Field(default=None, gt=0)
    stage: CandidateStage | None = None
    limit: int = Field(default=10, ge=1, le=20)


class CandidateHistoryArgs(_Args):
    candidate_id: int = Field(gt=0)


class DocumentSearchArgs(_Args):
    query: str = Field(min_length=1, max_length=300)
    top_k: int = Field(default=5, ge=1, le=10)


@dataclass(frozen=True, slots=True)
class ToolResult:
    data: dict[str, Any]
    sources: tuple[Source, ...] = ()


@dataclass(frozen=True, slots=True)
class ToolExecution:
    record: ToolCallRecord
    result: ToolResult


def authorize(ctx: ToolContext, allowed_roles: frozenset[UserRole]) -> None:
    if ctx.role not in allowed_roles or ctx.user_id <= 0:
        raise AppError(403, "tool_forbidden", "This tool is not available for the current user")


def _job_summary(db: Session, ctx: ToolContext, args: JobSummaryArgs) -> ToolResult:
    authorize(ctx, READ_ROLES)
    rows = tool_repo.job_summaries(db, args.status)
    jobs = [job_service.summary_from_row(row).model_dump(mode="json") for row in rows]
    return ToolResult({"jobs": jobs, "count": len(jobs)})


def _list_candidates(db: Session, ctx: ToolContext, args: CandidateListArgs) -> ToolResult:
    authorize(ctx, READ_ROLES)
    rows, total = tool_repo.candidates(db, args.job_id, args.stage, args.limit)
    candidates = [CandidateResponse.model_validate(row).model_dump(mode="json") for row in rows]
    return ToolResult({"candidates": candidates, "total": total, "returned": len(candidates)})


def _candidate_history(db: Session, ctx: ToolContext, args: CandidateHistoryArgs) -> ToolResult:
    authorize(ctx, READ_ROLES)
    if candidate_repo.get(db, args.candidate_id) is None:
        raise AppError(404, "candidate_not_found", "Candidate does not exist")
    events = [
        StageEventResponse.model_validate(event).model_dump(mode="json")
        for event in tool_repo.candidate_events(db, args.candidate_id)
    ]
    return ToolResult({"events": events, "count": len(events)})


def _search_documents(db: Session, ctx: ToolContext, args: DocumentSearchArgs) -> ToolResult:
    authorize(ctx, READ_ROLES)
    vector = embedding_service.embed([args.query])[0]
    rows = tool_repo.search_chunks(db, vector, args.top_k, settings.similarity_threshold)
    sources = tuple(
        Source(
            label=f"[{index}]",
            document_id=chunk.document_id,
            filename=filename,
            page=chunk.page,
            chunk_index=chunk.chunk_index,
            snippet=chunk.content[:400],
        )
        for index, (chunk, filename, _similarity) in enumerate(rows, start=1)
    )
    result = {
        "matches": [source.model_dump(mode="json") for source in sources],
        "count": len(sources),
    }
    if not sources:
        result["message"] = "No relevant passages found."
    return ToolResult(
        result,
        sources=sources,
    )


def _enum_schema(enum_type: type[Any]) -> dict[str, Any]:
    return {"type": "string", "enum": [member.value for member in enum_type]}


TOOL_SPECS: tuple[dict[str, Any], ...] = (
    {
        "type": "function",
        "function": {
            "name": "get_job_summary",
            "description": "List jobs with candidate counts by stage. Read-only.",
            "parameters": {
                "type": "object",
                "properties": {"status": _enum_schema(JobStatus)},
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_candidates",
            "description": "List candidates using optional structured job and stage filters only.",
            "parameters": {
                "type": "object",
                "properties": {
                    "job_id": {"type": "integer", "minimum": 1},
                    "stage": _enum_schema(CandidateStage),
                    "limit": {"type": "integer", "minimum": 1, "maximum": 20},
                },
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_candidate_history",
            "description": "Get the append-only stage history for one candidate. Read-only.",
            "parameters": {
                "type": "object",
                "properties": {"candidate_id": {"type": "integer", "minimum": 1}},
                "required": ["candidate_id"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_documents",
            "description": "Search uploaded documents by meaning and return cited passages.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "minLength": 1, "maxLength": 300},
                    "top_k": {"type": "integer", "minimum": 1, "maximum": 10},
                },
                "required": ["query"],
                "additionalProperties": False,
            },
        },
    },
)

TOOL_ARGS: dict[str, type[_Args]] = {
    "get_job_summary": JobSummaryArgs,
    "list_candidates": CandidateListArgs,
    "get_candidate_history": CandidateHistoryArgs,
    "search_documents": DocumentSearchArgs,
}

TOOL_HANDLERS: dict[str, Callable[..., ToolResult]] = {
    "get_job_summary": _job_summary,
    "list_candidates": _list_candidates,
    "get_candidate_history": _candidate_history,
    "search_documents": _search_documents,
}


def _error_result(code: str, message: str) -> ToolResult:
    return ToolResult({"error": {"code": code, "message": message}})


def execute_tool(call: LLMToolCall, ctx: ToolContext) -> ToolExecution:
    """Validate, authorize, and execute one tool call without raising to the LLM."""

    args_model = TOOL_ARGS.get(call.name)
    if args_model is None:
        result = _error_result("unknown_tool", f"Unknown tool: {call.name}")
    else:
        try:
            args = args_model.model_validate(call.arguments)
        except ValidationError:
            result = _error_result("invalid_tool_arguments", "Tool arguments are invalid")
        else:
            try:
                with tools_session() as db:
                    result = TOOL_HANDLERS[call.name](db, ctx, args)
            except AppError as exc:
                result = _error_result(exc.code, exc.message)
            except Exception:
                result = _error_result("tool_failed", "The tool could not complete")
    record = ToolCallRecord(name=call.name, arguments=call.arguments, result=result.data)
    return ToolExecution(record=record, result=result)
