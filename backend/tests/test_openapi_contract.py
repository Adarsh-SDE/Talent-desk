from fastapi.testclient import TestClient


def test_openapi_documents_single_chat_json_and_sse_contract(client: TestClient) -> None:
    schema = client.get("/api/openapi.json").json()
    operation = schema["paths"]["/api/chat"]["post"]
    assert "/api/chat/stream" not in schema["paths"]
    assert "application/json" in operation["responses"]["200"]["content"]
    assert "text/event-stream" in operation["responses"]["200"]["content"]
    request = operation["requestBody"]["content"]["application/json"]["schema"]
    assert request["$ref"].endswith("/ChatRequest")
