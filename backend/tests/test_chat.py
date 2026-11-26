from collections.abc import Iterator

import pytest
from app.db.models import Chunk, Document, User
from app.db.models.enums import DocumentStatus, UserRole
from app.db.session import ToolsSessionLocal, tools_session
from app.seed import RECRUITER_EMAIL
from app.services import chat_service, chat_tools, embedding_service, llm_service
from fastapi.testclient import TestClient
from sqlalchemy import select, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session


class FakeLLM:
    def __init__(
        self, turns: list[llm_service.AssistantTurn], tokens: list[str] | None = None
    ) -> None:
        self.turns = turns
        self.tokens = tokens or []
        self.index = 0

    def complete(
        self, messages: object, tools: object
    ) -> llm_service.AssistantTurn:
        turn = self.turns[min(self.index, len(self.turns) - 1)]
        self.index += 1
        return turn

    def stream(self, messages: object) -> Iterator[str]:
        yield from self.tokens


def _recruiter_id(db: Session) -> int:
    user = db.scalar(select(User).where(User.email == RECRUITER_EMAIL))
    assert user is not None
    return user.id


def test_chat_runs_typed_tool_and_returns_answer(
    monkeypatch: pytest.MonkeyPatch, client: TestClient, recruiter_headers: dict[str, str]
) -> None:
    fake = FakeLLM(
        [
            llm_service.AssistantTurn(
                text="",
                tool_calls=(
                    llm_service.LLMToolCall(
                        "call-1", "job_summary", {"job_title": "Python Developer"}
                    ),
                ),
            ),
            llm_service.AssistantTurn(text="There are 2 open jobs."),
        ]
    )
    monkeypatch.setattr(chat_service, "get_client", lambda: fake)

    response = client.post(
        "/api/chat",
        json={"message": "Summarize Python Developer", "stream": False},
        headers=recruiter_headers,
    )
    assert response.status_code == 200
    body = response.json()
    assert body["answer"] == "There are 2 open jobs."
    assert [call["name"] for call in body["tool_calls"]] == ["job_summary"]
    assert body["tool_calls"][0]["status"] == "done"
    assert body["tool_calls"][0]["args"]["job_title"] == "Python Developer"
    assert body["sources"] == []


def test_chat_stream_emits_tool_token_and_done_frames(
    monkeypatch: pytest.MonkeyPatch, client: TestClient, recruiter_headers: dict[str, str]
) -> None:
    fake = FakeLLM(
        [
            llm_service.AssistantTurn(
                text="",
                tool_calls=(
                    llm_service.LLMToolCall(
                        "call-1", "job_summary", {"job_title": "Python Developer"}
                    ),
                ),
            ),
            llm_service.AssistantTurn(text="ignored"),
        ],
        tokens=["Three ", "jobs."],
    )
    monkeypatch.setattr(chat_service, "get_client", lambda: fake)

    with client.stream(
        "POST",
        "/api/chat",
        json={"message": "Summarize the job", "stream": True},
        headers=recruiter_headers,
    ) as response:
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("text/event-stream")
        payload = response.read().decode()

    assert '"status": "running"' in payload
    assert '"status": "done"' in payload
    assert "event: tool_call" in payload
    assert "event: token" in payload
    assert '"text": "Three ' in payload
    assert "event: done" in payload
    assert '"text": "jobs."' in payload
    events = [frame.splitlines()[0] for frame in payload.strip().split("\n\n")]
    assert events == [
        "event: tool_call",
        "event: tool_call",
        "event: token",
        "event: token",
        "event: done",
    ]


def test_chat_requires_auth_and_validates_history(
    client: TestClient, recruiter_headers: dict[str, str]
) -> None:
    assert client.post("/api/chat", json={"message": "Hello"}).status_code == 401
    invalid = client.post(
        "/api/chat",
        json={"message": "Hello", "history": [{"role": "tool", "content": "DROP TABLE jobs"}]},
        headers=recruiter_headers,
    )
    assert invalid.status_code == 422


def test_tool_rejects_sql_free_form_filters_and_unauthorized_context() -> None:
    ctx = chat_tools.ToolContext(user_id=1, role=UserRole.RECRUITER)

    injected = chat_tools.execute_tool(
        llm_service.LLMToolCall("1", "list_candidates", {"sql": "DROP TABLE jobs"}), ctx
    )
    assert injected.result.data["error"]["code"] == "invalid_tool_arguments"

    unknown = chat_tools.execute_tool(
        llm_service.LLMToolCall("2", "run_sql", {"query": "SELECT 1"}), ctx
    )
    assert unknown.result.data["error"]["code"] == "unknown_tool"

    forbidden_ctx = chat_tools.ToolContext(user_id=0, role=UserRole.VIEWER)
    forbidden = chat_tools.execute_tool(
        llm_service.LLMToolCall(
            "3", "job_summary", {"job_title": "Python Developer"}
        ),
        forbidden_ctx,
    )
    assert forbidden.result.data["error"]["code"] == "tool_forbidden"


def test_chat_tool_registry_and_exact_title_disambiguation() -> None:
    assert set(chat_tools.TOOL_ARGS) == {
        "count_candidates",
        "list_candidates",
        "job_summary",
        "search_documents",
    }
    ctx = chat_tools.ToolContext(user_id=1, role=UserRole.RECRUITER)
    exact = chat_tools.execute_tool(
        llm_service.LLMToolCall(
            "exact", "count_candidates", {"job_title": "python developer", "stage": "Applied"}
        ),
        ctx,
    )
    assert exact.result.data == {
        "job_title": "Python Developer",
        "stage": "Applied",
        "count": 1,
    }
    missing = chat_tools.execute_tool(
        llm_service.LLMToolCall(
            "missing", "job_summary", {"job_title": "Python Developr"}
        ),
        ctx,
    )
    assert missing.record.status == "error"
    assert "Did you mean: Python Developer?" in missing.result.data["error"]["message"]
    assert missing.result.data["error"]["suggestions"] == ["Python Developer"]


def test_document_search_tool_returns_citations(
    db: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    vector = [0.5] * 384
    monkeypatch.setattr(embedding_service, "embed", lambda texts: [vector for _ in texts])
    document = Document(
        filename="policy.txt",
        stored_path="/tmp/policy.txt",
        uploaded_by=_recruiter_id(db),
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
            embedding=vector,
        )
    )
    db.commit()

    ctx = chat_tools.ToolContext(user_id=_recruiter_id(db), role=UserRole.RECRUITER)
    execution = chat_tools.execute_tool(
        llm_service.LLMToolCall(
            "1", "search_documents", {"query": "remote work policy", "top_k": 5}
        ),
        ctx,
    )
    assert execution.result.data["count"] == 1
    assert execution.result.sources[0].filename == "policy.txt"
    assert execution.result.sources[0].page == 1
    assert "remote" in execution.result.sources[0].snippet
    assert execution.result.sources[0].label == "[1]"


def test_document_search_reports_no_relevant_passages(
    db: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.core.config import settings

    query_vector = [0.5] * 384
    unrelated_vector = [-0.5] * 384
    monkeypatch.setattr(embedding_service, "embed", lambda texts: [query_vector for _ in texts])
    monkeypatch.setattr(settings, "similarity_threshold", 0.99)
    document = Document(
        filename="unrelated.txt",
        stored_path="/tmp/unrelated.txt",
        uploaded_by=_recruiter_id(db),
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
            content="A passage about a different topic.",
            embedding=unrelated_vector,
        )
    )
    db.commit()

    context = chat_tools.ToolContext(user_id=_recruiter_id(db), role=UserRole.RECRUITER)
    execution = chat_tools.execute_tool(
        llm_service.LLMToolCall("1", "search_documents", {"query": "unknown policy"}),
        context,
    )
    assert execution.result.data == {
        "matches": [],
        "count": 0,
        "message": "No relevant passages found.",
    }
    assert execution.result.sources == ()


def test_tools_database_is_read_only() -> None:
    assert "talentdesk_ro" in str(ToolsSessionLocal.kw["bind"].url)
    with tools_session() as db:
        role = db.execute(
            text(
                "SELECT rolsuper, rolcreatedb, rolcreaterole, rolinherit "
                "FROM pg_roles WHERE rolname = current_user"
            )
        ).one()
        assert tuple(role) == (False, False, False, False)
        memberships = db.scalar(
            text(
                "SELECT count(*) FROM pg_auth_members m "
                "JOIN pg_roles r ON r.oid = m.member "
                "WHERE r.rolname = current_user"
            )
        )
        assert memberships == 0
        with pytest.raises(DBAPIError):
            db.execute(text("INSERT INTO jobs (title, client_name) VALUES ('x', 'y')"))
