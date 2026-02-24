# API 스키마 문서

## 1. 기본 정보

- Base URL (local): `http://127.0.0.1:8000`
- OpenAI-compatible Base URL: `http://127.0.0.1:8000/v1`
- Content-Type: `application/json`
- Swagger: `GET /docs`
- OpenAPI JSON: `GET /openapi.json`

## 2. 공통 스키마

### InferRequest

```json
{
  "type": "object",
  "required": ["text"],
  "properties": {
    "text": { "type": "string" }
  }
}
```

### InferResponse

```json
{
  "type": "object",
  "required": ["output", "request_id", "latency_ms"],
  "properties": {
    "output": { "type": "string" },
    "request_id": { "type": "string" },
    "latency_ms": { "type": "integer" }
  }
}
```

### ErrorResponse

```json
{
  "type": "object",
  "required": ["request_id", "error"],
  "properties": {
    "request_id": { "type": "string" },
    "error": {
      "type": "object",
      "required": ["code", "message"],
      "properties": {
        "code": { "type": "string" },
        "message": { "type": "string" }
      }
    }
  }
}
```

## 3. 엔드포인트 명세

### 3.1 `GET /health`

응답 예시:

```json
{
  "status": "ok",
  "app": "metacode-practice",
  "provider": "ollama"
}
```

---

### 3.2 `POST /infer`

요청:

```json
{ "text": "FastAPI와 Docker로 LLM 추론 API를 만듭니다." }
```

성공 응답:

```json
{
  "output": "요약: ...",
  "request_id": "demo-001",
  "latency_ms": 42
}
```

에러 코드:

- `EMPTY_INPUT` (400)
- `INPUT_TOO_LONG` (400)
- `MODEL_CONFIG_ERROR` (500)
- `INFER_BACKEND_ERROR` (502)
- `INTERNAL_ERROR` (500)

---

### 3.3 `GET /v1/models` (OpenAI-compatible)

응답 예시:

```json
{
  "object": "list",
  "data": [
    {
      "id": "llama3.2:3b",
      "object": "model",
      "created": 1739980000,
      "owned_by": "ollama"
    }
  ]
}
```

---

### 3.4 `POST /v1/chat/completions` (OpenAI-compatible)

요청 예시:

```json
{
  "model": "llama3.2:3b",
  "messages": [
    { "role": "user", "content": "안녕! 자기소개 해줘." }
  ],
  "temperature": 0.2,
  "stream": false
}
```

성공 응답 (non-stream):

```json
{
  "id": "chatcmpl-123",
  "object": "chat.completion",
  "created": 1739980000,
  "model": "llama3.2:3b",
  "choices": [
    {
      "index": 0,
      "message": {
        "role": "assistant",
        "content": "..."
      },
      "finish_reason": "stop"
    }
  ],
  "usage": {
    "prompt_tokens": 7,
    "completion_tokens": 12,
    "total_tokens": 19
  }
}
```

스트리밍(`stream=true`):

- `Content-Type: text/event-stream`
- SSE `chat.completion.chunk` 이벤트 반환
- 종료 시 `data: [DONE]`

OpenAI 호환 에러 포맷:

```json
{
  "error": {
    "message": "messages is required",
    "type": "invalid_request_error",
    "param": null,
    "code": "empty_messages"
  }
}
```

## 4. Provider 동작

- `LLM_PROVIDER=ollama`
  - 실제 모델 호출 경로
  - `POST {OLLAMA_BASE_URL}/api/chat`

- `LLM_PROVIDER=mock`
  - 테스트/오프라인용 더미 응답
