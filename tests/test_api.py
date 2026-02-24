import os

os.environ["LLM_PROVIDER"] = "mock"
os.environ["MAX_INPUT_CHARS"] = "2000"

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["provider"] == "mock"


def test_infer_success():
    r = client.post(
        "/infer",
        headers={"x-request-id": "demo-test-1"},
        json={"text": "FastAPI와 Docker 실습입니다."},
    )
    assert r.status_code == 200

    body = r.json()
    assert body["request_id"] == "demo-test-1"
    assert isinstance(body["latency_ms"], int)
    assert body["latency_ms"] >= 0
    assert body["output"].startswith("요약:")
    assert r.headers["x-request-id"] == "demo-test-1"
    assert int(r.headers["x-latency-ms"]) >= 0


def test_infer_logs_response_metadata(monkeypatch):
    logs = []

    def fake_log_json(_logger, payload):
        logs.append(payload)

    monkeypatch.setattr("app.main.log_json", fake_log_json)

    r = client.post(
        "/infer",
        headers={"x-request-id": "infer-log-1"},
        json={"text": "응답 로깅 테스트"},
    )
    assert r.status_code == 200

    matching = [item for item in logs if item.get("event") == "infer" and item.get("status") == 200]
    assert matching, "infer success log was not emitted"
    payload = matching[-1]
    assert payload["request_id"] == "infer-log-1"
    assert payload["latency_ms"] >= 0
    assert payload["response_len"] >= 1
    assert isinstance(payload["response_preview"], str)


def test_infer_empty_input():
    r = client.post("/infer", json={"text": "   "})
    assert r.status_code == 400
    assert r.json()["error"]["code"] == "EMPTY_INPUT"


def test_infer_too_long_input():
    r = client.post("/infer", json={"text": "a" * 3001})
    assert r.status_code == 400
    assert r.json()["error"]["code"] == "INPUT_TOO_LONG"


def test_v1_models():
    r = client.get("/v1/models")
    assert r.status_code == 200
    body = r.json()
    assert body["object"] == "list"
    assert len(body["data"]) >= 1
    assert body["data"][0]["id"] == "mock-model"


def test_v1_chat_completions_non_stream():
    r = client.post(
        "/v1/chat/completions",
        headers={"x-request-id": "chat-test-1"},
        json={
            "model": "mock-model",
            "messages": [{"role": "user", "content": "안녕, 자기소개 해줘"}],
            "temperature": 0.2,
            "stream": False,
        },
    )
    assert r.status_code == 200
    body = r.json()
    assert body["object"] == "chat.completion"
    assert body["model"] == "mock-model"
    assert body["choices"][0]["message"]["role"] == "assistant"
    assert "안녕" in body["choices"][0]["message"]["content"]
    assert "usage" in body
    assert r.headers["x-request-id"] == "chat-test-1"
    assert int(r.headers["x-latency-ms"]) >= 0


def test_v1_chat_completions_stream():
    with client.stream(
        "POST",
        "/v1/chat/completions",
        headers={"x-request-id": "chat-stream-1"},
        json={
            "model": "mock-model",
            "messages": [{"role": "user", "content": "스트리밍 테스트"}],
            "stream": True,
        },
    ) as r:
        assert r.status_code == 200
        content_type = r.headers.get("content-type", "")
        assert "text/event-stream" in content_type
        assert r.headers["x-request-id"] == "chat-stream-1"
        streamed_text = "".join(list(r.iter_text()))

    assert "data: [DONE]" in streamed_text
    assert "chat.completion.chunk" in streamed_text


def test_v1_chat_completion_logs_response_metadata(monkeypatch):
    logs = []

    def fake_log_json(_logger, payload):
        logs.append(payload)

    monkeypatch.setattr("app.main.log_json", fake_log_json)

    r = client.post(
        "/v1/chat/completions",
        headers={"x-request-id": "chat-log-1"},
        json={
            "model": "mock-model",
            "messages": [{"role": "user", "content": "로깅 확인"}],
            "stream": False,
        },
    )
    assert r.status_code == 200

    matching = [
        item
        for item in logs
        if item.get("event") == "chat_completion"
        and item.get("status") == 200
        and item.get("stream") is False
    ]
    assert matching, "chat_completion success log was not emitted"
    payload = matching[-1]
    assert payload["request_id"] == "chat-log-1"
    assert payload["latency_ms"] >= 0
    assert payload["response_len"] >= 1
    assert isinstance(payload["response_preview"], str)
