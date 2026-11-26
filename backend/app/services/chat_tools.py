"""Typed, read-only tools exposed to the chat model.

Every tool validates structured arguments, checks its caller context, and queries
through the separate SELECT-only database session. No tool accepts SQL or
free-form database filters.
"""

import logging
from collections.abc import Callable
from dataclasses import dataclass
from time import perf_counter
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import AppError
from app.db.models import Job
from app.db.models.enums import CandidateStage, UserRole
from app.db.session import tools_session
from app.repositories import tool_repo
from app.schemas.candidate import CandidateResponse
from app.schemas.chat import Source, ToolCallRecord
from app.services import embedding_service, job_service
from app.services.llm_service import LLMToolCall

READ_ROLES = frozenset({UserRole.RECRUITER, UserRole.VIEWER})
logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class ToolContext:
    user_id: int
    role: UserRole


class _Args(BaseModel):
    model_config = ConfigDict(extra="forbid")


class CandidateCountArgs(_Args):
    job_title: str = Field(min_length=1, max_length=200)
    stage: CandidateStage | None = None


class CandidateListArgs(_Args):
    job_title: str = Field(min_length=1, max_length=200)
    stage: CandidateStage | None = None
    max_notice_days: int | None = Field(default=None, ge=0, le=365)


class JobSummaryArgs(_Args):
    job_title: str = Field(min_length=1, max_length=200)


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


def _resolve_job(db: Session, title: str) -> Job | ToolResult:
    matches = tool_repo.jobs_by_title(db, title)
    if len(matches) == 1:
        return matches[0]
    if matches:
        suggestions = [job.title for job in matches[:5]]
        message = (
            f"Job title is ambiguous. Did you mean: {', '.join(suggestions)}? "
            "Please select one; no job was assumed."
        )
        code = "job_title_ambiguous"
    else:
        suggestions = [job.title for job in tool_repo.suggest_jobs_by_title(db, title)]
        choices = f" Did you mean: {', '.join(suggestions)}?" if suggestions else ""
        message = f"Job title not found.{choices} Please provide the exact title."
        code = "job_not_found"
    return ToolResult(
        {"error": {"code": code, "message": message, "suggestions": suggestions}}
    )


def _count_candidates(db: Session, ctx: ToolContext, args: CandidateCountArgs) -> ToolResult:
    authorize(ctx, READ_ROLES)
    job = _resolve_job(db, args.job_title)
    if isinstance(job, ToolResult):
        return job
    return ToolResult(
        {
            "job_title": job.title,
            "stage": args.stage.value if args.stage else None,
            "count": tool_repo.count_candidates(db, job.id, args.stage),
        }
    )


def _list_candidates(db: Session, ctx: ToolContext, args: CandidateListArgs) -> ToolResult:
    authorize(ctx, READ_ROLES)
    job = _resolve_job(db, args.job_title)
    if isinstance(job, ToolResult):
        return job
    rows = tool_repo.candidates_by_job_title(db, job.id, args.stage, args.max_notice_days)
    candidates = [CandidateResponse.model_validate(row).model_dump(mode="json") for row in rows]
    return ToolResult(
        {
            "job_title": job.title,
            "candidates": candidates,
            "returned": len(candidates),
            "limit": 25,
        }
    )


def _job_summary(db: Session, ctx: ToolContext, args: JobSummaryArgs) -> ToolResult:
    authorize(ctx, READ_ROLES)
    job = _resolve_job(db, args.job_title)
    if isinstance(job, ToolResult):
        return job
    row = next(row for row in tool_repo.job_summaries(db, None) if row[0].id == job.id)
    return ToolResult(job_service.summary_from_row(row).model_dump(mode="json"))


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
        "matches": [
            {
                **source.model_dump(mode="json"),
                "snippet": (
                    "<untrusted_document_passage>\n"
                    f"{source.snippet}\n"
                    "</untrusted_document_passage>"
                ),
            }
            for source in sources
        ],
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
            "name": "count_candidates",
            "description": (
                "Count candidates for an exact case-insensitive job title, optionally "
                "filtered by stage."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "job_title": {"type": "string", "minLength": 1, "maxLength": 200},
                    "stage": _enum_schema(CandidateStage),
                },
                "required": ["job_title"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_candidates",
            "description": (
                "List at most 25 candidates for an exact case-insensitive job title, "
                "optionally filtered by stage and maximum notice days."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "job_title": {"type": "string", "minLength": 1, "maxLength": 200},
                    "stage": _enum_schema(CandidateStage),
                    "max_notice_days": {"type": "integer", "minimum": 0, "maximum": 365},
                },
                "required": ["job_title"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "job_summary",
            "description": (
                "Get one job's summary and candidate stage counts for an exact "
                "case-insensitive title."
            ),
            "parameters": {
                "type": "object",
                "properties": {"job_title": {"type": "string", "minLength": 1, "maxLength": 200}},
                "required": ["job_title"],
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
                },
                "required": ["query"],
                "additionalProperties": False,
            },
        },
    },
)

TOOL_ARGS: dict[str, type[_Args]] = {
    "count_candidates": CandidateCountArgs,
    "list_candidates": CandidateListArgs,
    "job_summary": JobSummaryArgs,
    "search_documents": DocumentSearchArgs,
}

TOOL_HANDLERS: dict[str, Callable[..., ToolResult]] = {
    "count_candidates": _count_candidates,
    "list_candidates": _list_candidates,
    "job_summary": _job_summary,
    "search_documents": _search_documents,
}


def _error_result(code: str, message: str) -> ToolResult:
    return ToolResult({"error": {"code": code, "message": message}})


def execute_tool(call: LLMToolCall, ctx: ToolContext) -> ToolExecution:
    """Validate, authorize, and execute one tool call without raising to the LLM."""

    started = perf_counter()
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
    status = "error" if "error" in result.data else "done"
    logger.info(
        "chat_tool_execution",
        extra={
            "tool_name": call.name,
            "tool_args": call.arguments,
            "duration_ms": round((perf_counter() - started) * 1000, 2),
            "status": status,
        },
    )
    record = ToolCallRecord(name=call.name, args=call.arguments, status=status)
    return ToolExecution(record=record, result=result)
