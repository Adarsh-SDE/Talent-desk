import json

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from app.core.deps import get_current_user
from app.db.models.user import User
from app.schemas.chat import ChatRequest, ChatResponse, StreamFrame
from app.schemas.common import ErrorEnvelope
from app.services import chat_service, chat_tools

router = APIRouter(prefix="/chat", tags=["Chat"])

ERRORS = {
    401: {"model": ErrorEnvelope, "description": "Missing or invalid token"},
    422: {"model": ErrorEnvelope, "description": "Invalid request"},
    502: {"model": ErrorEnvelope, "description": "LLM provider unavailable"},
}


def _context(user: User) -> chat_tools.ToolContext:
    return chat_tools.ToolContext(user_id=user.id, role=user.role)


def _sse_frame(frame: StreamFrame) -> str:
    data = json.dumps(frame.data, default=str)
    return f"event: {frame.event}\ndata: {data}\n\n"


@router.post(
    "",
    response_model=ChatResponse,
    summary="Ask the recruitment assistant",
    description="Uses typed read-only tools over jobs, candidates, history, and documents.",
    responses=ERRORS,
)
def ask(payload: ChatRequest, user: User = Depends(get_current_user)) -> ChatResponse:
    return chat_service.chat(payload, _context(user))


@router.post(
    "/stream",
    response_class=StreamingResponse,
    summary="Ask the assistant with server-sent events",
    description="Streams token, tool, done, and error events as text/event-stream frames.",
    responses=ERRORS,
)
def ask_stream(
    payload: ChatRequest, user: User = Depends(get_current_user)
) -> StreamingResponse:
    frames = chat_service.stream_chat(payload, _context(user))
    return StreamingResponse(
        (_sse_frame(frame) for frame in frames),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
