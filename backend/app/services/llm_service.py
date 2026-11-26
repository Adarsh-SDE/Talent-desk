"""Provider adapters for direct LLM function calling (no orchestration framework)."""

import json
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from functools import lru_cache
from typing import Any, Literal, Protocol

from google import genai
from google.genai import types as gemini_types
from groq import Groq

from app.core.config import settings

MessageRole = Literal["system", "user", "assistant", "tool"]


@dataclass(frozen=True, slots=True)
class LLMToolCall:
    id: str
    name: str
    arguments: dict[str, Any]


@dataclass(frozen=True, slots=True)
class LLMMessage:
    role: MessageRole
    content: str = ""
    tool_calls: tuple[LLMToolCall, ...] = ()
    tool_name: str | None = None


@dataclass(frozen=True, slots=True)
class AssistantTurn:
    text: str
    tool_calls: tuple[LLMToolCall, ...] = ()


class LLMError(Exception):
    """A normalized provider failure that the API layer can render as a 502."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


class LLMClient(Protocol):
    def complete(
        self, messages: Sequence[LLMMessage], tools: Sequence[dict[str, Any]]
    ) -> AssistantTurn: ...

    def stream(self, messages: Sequence[LLMMessage]) -> Iterator[str]: ...


@lru_cache(maxsize=1)
def _groq_client() -> Groq:
    return Groq(
        api_key=settings.groq_api_key,
        timeout=settings.llm_timeout_seconds,
        max_retries=0,
    )


@lru_cache(maxsize=1)
def _gemini_client() -> genai.Client:
    return genai.Client(
        api_key=settings.gemini_api_key,
        http_options=gemini_types.HttpOptions(
            timeout=int(settings.llm_timeout_seconds * 1000)
        ),
    )


def _provider_error(exc: Exception, provider: str) -> LLMError:
    if getattr(exc, "status_code", None) == 429 or type(exc).__name__ == "RateLimitError":
        return LLMError("rate_limited", f"The {provider} service is rate limited")
    if "timeout" in type(exc).__name__.lower() or isinstance(exc, TimeoutError):
        return LLMError("llm_timeout", f"The {provider} request timed out")
    return LLMError("llm_unavailable", f"The {provider} request failed")


def _parse_arguments(raw: str) -> dict[str, Any]:
    try:
        parsed = json.loads(raw or "{}")
    except (TypeError, ValueError) as exc:
        raise LLMError("invalid_tool_call", "The model returned malformed tool arguments") from exc
    if not isinstance(parsed, dict):
        raise LLMError("invalid_tool_call", "The model returned non-object tool arguments")
    return parsed


def _groq_messages(messages: Sequence[LLMMessage]) -> list[dict[str, Any]]:
    payload: list[dict[str, Any]] = []
    for message in messages:
        item: dict[str, Any] = {"role": message.role, "content": message.content}
        if message.tool_calls:
            item["tool_calls"] = [
                {
                    "id": call.id,
                    "type": "function",
                    "function": {
                        "name": call.name,
                        "arguments": json.dumps(call.arguments),
                    },
                }
                for call in message.tool_calls
            ]
        if message.role == "tool":
            item["tool_call_id"] = message.tool_name or "tool"
        payload.append(item)
    return payload


class GroqClient:
    """Direct Groq chat-completions client with OpenAI-style function calling."""

    def _request(
        self, messages: Sequence[LLMMessage], tools: Sequence[dict[str, Any]], stream: bool
    ) -> Any:
        kwargs: dict[str, Any] = {
            "model": settings.llm_model,
            "messages": _groq_messages(messages),
            "temperature": 0.2,
            "max_completion_tokens": 1024,
            "stream": stream,
        }
        if tools:
            kwargs["tools"] = list(tools)
            kwargs["tool_choice"] = "auto"
        try:
            return _groq_client().chat.completions.create(**kwargs)
        except Exception as exc:
            raise _provider_error(exc, "Groq") from exc

    def complete(
        self, messages: Sequence[LLMMessage], tools: Sequence[dict[str, Any]]
    ) -> AssistantTurn:
        try:
            response = self._request(messages, tools, stream=False)
            message = response.choices[0].message
            calls = tuple(
                LLMToolCall(
                    id=call.id or call.function.name,
                    name=call.function.name,
                    arguments=_parse_arguments(call.function.arguments),
                )
                for call in (message.tool_calls or [])
            )
            return AssistantTurn(text=message.content or "", tool_calls=calls)
        except LLMError:
            raise
        except Exception as exc:
            raise _provider_error(exc, "Groq") from exc

    def stream(self, messages: Sequence[LLMMessage]) -> Iterator[str]:
        try:
            for chunk in self._request(messages, (), stream=True):
                choices = chunk.choices or []
                if choices and choices[0].delta.content:
                    yield choices[0].delta.content
        except LLMError:
            raise
        except Exception as exc:
            raise _provider_error(exc, "Groq") from exc


def _gemini_tool_payload(content: str) -> dict[str, Any]:
    try:
        parsed = json.loads(content)
    except ValueError:
        return {"result": content}
    return {"result": parsed}


def _gemini_contents(messages: Sequence[LLMMessage]) -> tuple[str | None, list[Any]]:
    system: str | None = None
    contents: list[Any] = []
    for message in messages:
        if message.role == "system":
            system = message.content
        elif message.role == "user":
            contents.append(
                gemini_types.Content(
                    role="user", parts=[gemini_types.Part.from_text(text=message.content)]
                )
            )
        elif message.tool_calls:
            parts = [
                gemini_types.Part.from_function_call(name=call.name, args=call.arguments)
                for call in message.tool_calls
            ]
            contents.append(gemini_types.Content(role="model", parts=parts))
        elif message.role == "assistant":
            contents.append(
                gemini_types.Content(
                    role="model", parts=[gemini_types.Part.from_text(text=message.content)]
                )
            )
        else:
            contents.append(
                gemini_types.Content(
                    role="tool",
                    parts=[
                        gemini_types.Part.from_function_response(
                            name=message.tool_name or "tool",
                            response=_gemini_tool_payload(message.content),
                        )
                    ],
                )
            )
    return system, contents


def _gemini_config(
    tools: Sequence[dict[str, Any]], system: str | None, stream: bool
) -> Any:
    declarations = [
        gemini_types.FunctionDeclaration(
            name=spec["function"]["name"],
            description=spec["function"]["description"],
            parameters_json_schema=spec["function"]["parameters"],
        )
        for spec in tools
    ]
    config_kwargs: dict[str, Any] = {
        "temperature": 0.2,
        "max_output_tokens": 1024,
        "automatic_function_calling": gemini_types.AutomaticFunctionCallingConfig(disable=True),
    }
    if system:
        config_kwargs["system_instruction"] = system
    if declarations:
        config_kwargs["tools"] = [gemini_types.Tool(function_declarations=declarations)]
    if stream:
        config_kwargs["automatic_continuation"] = False
    return gemini_types.GenerateContentConfig(**config_kwargs)


class GeminiClient:
    """Direct Gemini SDK client using the same normalized tool-call contract."""

    def complete(
        self, messages: Sequence[LLMMessage], tools: Sequence[dict[str, Any]]
    ) -> AssistantTurn:
        system, contents = _gemini_contents(messages)
        try:
            response = _gemini_client().models.generate_content(
                model=settings.llm_model,
                contents=contents,
                config=_gemini_config(tools, system, stream=False),
            )
            calls = tuple(
                LLMToolCall(
                    id=f"{call.name}-{index}",
                    name=call.name,
                    arguments=dict(call.args or {}),
                )
                for index, call in enumerate(response.function_calls or [])
            )
            return AssistantTurn(text=response.text or "", tool_calls=calls)
        except LLMError:
            raise
        except Exception as exc:
            raise _provider_error(exc, "Gemini") from exc

    def stream(self, messages: Sequence[LLMMessage]) -> Iterator[str]:
        system, contents = _gemini_contents(messages)
        try:
            for chunk in _gemini_client().models.generate_content_stream(
                model=settings.llm_model,
                contents=contents,
                config=_gemini_config((), system, stream=True),
            ):
                if chunk.text:
                    yield chunk.text
        except LLMError:
            raise
        except Exception as exc:
            raise _provider_error(exc, "Gemini") from exc


def get_client() -> LLMClient:
    if settings.llm_provider == "groq":
        if not settings.groq_api_key:
            raise LLMError("llm_unavailable", "GROQ_API_KEY is not configured")
        return GroqClient()
    if not settings.gemini_api_key:
        raise LLMError("llm_unavailable", "GEMINI_API_KEY is not configured")
    return GeminiClient()
