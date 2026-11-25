import json
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass, field
from typing import Any

from app.core.errors import AppError
from app.schemas.chat import (
    ChatRequest,
    ChatResponse,
    Citation,
    StreamFrame,
    ToolCallRecord,
)
from app.services import chat_tools
from app.services.llm_service import AssistantTurn, LLMError, LLMMessage, get_client

SYSTEM_PROMPT = (
    "You are the TalentDesk recruitment assistant. Use the provided read-only tools "
    "for facts about jobs, candidates, stage history, and uploaded documents. "
    "Never invent numbers. Cite document sources when answering from documents. "
    "Do not attempt to modify data."
)
MAX_TOOL_ROUNDS = 4


@dataclass(slots=True)
class ChatState:
    tool_calls: list[ToolCallRecord] = field(default_factory=list)
    sources: list[Citation] = field(default_factory=list)

    def add(self, execution: chat_tools.ToolExecution) -> None:
        self.tool_calls.append(execution.record)
        for source in execution.result.sources:
            if source not in self.sources:
                self.sources.append(source)


@dataclass(slots=True)
class PreparedChat:
    messages: list[LLMMessage]
    answer: AssistantTurn
    state: ChatState


def _initial_messages(payload: ChatRequest) -> list[LLMMessage]:
    messages = [LLMMessage(role="system", content=SYSTEM_PROMPT)]
    messages.extend(
        LLMMessage(role=item.role.value, content=item.content) for item in payload.history[-10:]
    )
    messages.append(LLMMessage(role="user", content=payload.message))
    return messages


def _complete(
    messages: Sequence[LLMMessage], tools: Sequence[dict[str, Any]]
) -> AssistantTurn:
    try:
        return get_client().complete(messages, tools)
    except LLMError as exc:
        raise AppError(502, exc.code, exc.message) from exc


def _resolve_tools(
    payload: ChatRequest,
    ctx: chat_tools.ToolContext,
    on_tool: Callable[[ToolCallRecord], None] | None,
) -> PreparedChat:
    messages = _initial_messages(payload)
    state = ChatState()
    for _ in range(MAX_TOOL_ROUNDS):
        turn = _complete(messages, chat_tools.TOOL_SPECS)
        if not turn.tool_calls:
            return PreparedChat(messages=messages, answer=turn, state=state)
        messages.append(
            LLMMessage(role="assistant", content=turn.text, tool_calls=turn.tool_calls)
        )
        for call in turn.tool_calls:
            execution = chat_tools.execute_tool(call, ctx)
            state.add(execution)
            messages.append(
                LLMMessage(
                    role="tool",
                    content=json.dumps(execution.result.data, default=str),
                    tool_name=execution.record.name,
                )
            )
            if on_tool is not None:
                on_tool(execution.record)
    raise AppError(502, "tool_loop_limit", "The assistant could not complete the request")


def chat(payload: ChatRequest, ctx: chat_tools.ToolContext) -> ChatResponse:
    prepared = _resolve_tools(payload, ctx, None)
    return ChatResponse(
        answer=prepared.answer.text,
        tool_calls=prepared.state.tool_calls,
        sources=prepared.state.sources,
    )


def stream_chat(
    payload: ChatRequest, ctx: chat_tools.ToolContext
) -> Iterator[StreamFrame]:
    pending: list[StreamFrame] = []
    try:
        prepared = _resolve_tools(
            payload,
            ctx,
            on_tool=lambda record: pending.append(
                StreamFrame(event="tool", data=record.model_dump(mode="json"))
            ),
        )
    except AppError as exc:
        yield StreamFrame(
            event="error", data={"code": exc.code, "message": exc.message}
        )
        return

    yield from pending
    tokens: list[str] = []
    try:
        for token in get_client().stream(prepared.messages):
            tokens.append(token)
            yield StreamFrame(event="token", data={"delta": token})
    except LLMError as exc:
        yield StreamFrame(event="error", data={"code": exc.code, "message": exc.message})
        return

    answer = "".join(tokens) or prepared.answer.text
    yield StreamFrame(
        event="done",
        data={
            "answer": answer,
            "tool_calls": [record.model_dump(mode="json") for record in prepared.state.tool_calls],
            "sources": [source.model_dump(mode="json") for source in prepared.state.sources],
        },
    )
