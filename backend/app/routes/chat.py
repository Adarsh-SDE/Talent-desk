import json

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse, StreamingResponse

from app.core.deps import get_current_user
from app.db.models.user import User
from app.schemas.chat import ChatRequest, ChatResponse, StreamFrame
from app.schemas.common import ErrorEnvelope
from app.services import chat_service, chat_tools

router = APIRouter(prefix="/chat", tags=["Chat"])

ERRORS = {
    401: {"model": ErrorEnvelope, "description": "Missing or invalid token"},
    422: {"model": ErrorEnvelope, "description": "Invalid request"},
    429: {"model": ErrorEnvelope, "description": "LLM provider rate limit reached"},
    502: {"model": ErrorEnvelope, "description": "LLM provider unavailable"},
    504: {"model": ErrorEnvelope, "description": "LLM provider timed out"},
}


def _context(user: User) -> chat_tools.ToolContext:
    return chat_tools.ToolContext(user_id=user.id, role=user.role)


def _sse_frame(frame: StreamFrame) -> str:
    data = json.dumps(frame.data, default=str)
    return f"event: {frame.event}\ndata: {data}\n\n"


@router.post(
    "",
    response_model=ChatResponse,
    response_class=StreamingResponse,
    summary="Ask the recruitment assistant",
    description=(
        "Set stream=true for token, tool_call, sources, done, and error SSE events; "
        "stream=false returns JSON."
    ),
    openapi_extra={
        "responses": {
            "200": {
                "description": "JSON when stream=false; server-sent events when stream=true.",
                "content": {
                    "application/json": {"schema": ChatResponse.model_json_schema()},
                    "text/event-stream": {
                        "schema": {"type": "string"},
                        "example": (
                            "event: token\\ndata: {\\\"text\\\":\\\"Answer\\\"}\\n\\n"
                            "event: done\\ndata: {}\\n\\n"
                        ),
                    },
                },
            }
        }
    },
    responses=ERRORS,
)
def ask(
    payload: ChatRequest, user: User = Depends(get_current_user)
) -> ChatResponse | StreamingResponse:
    context = _context(user)
    if not payload.stream:
        result = chat_service.chat(payload, context)
        return JSONResponse(result.model_dump(mode="json"))
    frames = chat_service.stream_chat(payload, _context(user))
    return StreamingResponse(
        (_sse_frame(frame) for frame in frames),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )
