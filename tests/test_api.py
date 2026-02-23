import os

os.environ["LLM_PROVIDER"] = "mock"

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


def test_infer_empty_input():
    r = client.post("/infer", json={"text": "   "})
    assert r.status_code == 400
    assert r.json()["error"]["code"] == "EMPTY_INPUT"


def test_infer_too_long_input():
    r = client.post("/infer", json={"text": "a" * 3001})
    assert r.status_code == 400
    assert r.json()["error"]["code"] == "INPUT_TOO_LONG"
