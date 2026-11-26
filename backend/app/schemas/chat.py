from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class ChatRole(StrEnum):
    USER = "user"
    ASSISTANT = "assistant"


class ChatMessage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: ChatRole
    content: str = Field(min_length=1, max_length=2000)


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: str = Field(
        min_length=1, max_length=2000, examples=["How many candidates are Applied?"]
    )
    history: list[ChatMessage] = Field(default_factory=list, max_length=20)
    stream: bool = True


class Source(BaseModel):
    label: str
    document_id: int
    filename: str
    page: int
    chunk_index: int
    snippet: str = Field(max_length=400)


class ToolCallRecord(BaseModel):
    name: str
    args: dict[str, Any]
    status: Literal["done", "error"]


class ChatResponse(BaseModel):
    answer: str
    tool_calls: list[ToolCallRecord] = Field(default_factory=list)
    sources: list[Source] = Field(default_factory=list)


class StreamFrame(BaseModel):
    event: Literal["token", "tool_call", "sources", "done", "error"]
    data: dict[str, Any]
