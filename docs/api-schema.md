# API 스키마 문서

## 1. 기본 정보

- Base URL (local): `http://127.0.0.1:8000`
- Content-Type: `application/json`
- API docs (FastAPI Swagger): `GET /docs`
- OpenAPI JSON: `GET /openapi.json`

## 2. 데이터 스키마

### 2.1 InferRequest

```json
{
  "type": "object",
  "required": ["text"],
  "properties": {
    "text": {
      "type": "string",
      "description": "Input text to infer on"
    }
  }
}
```

### 2.2 InferResponse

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

### 2.3 ErrorBody

```json
{
  "type": "object",
  "required": ["code", "message"],
  "properties": {
    "code": { "type": "string" },
    "message": { "type": "string" }
  }
}
```

### 2.4 ErrorResponse

```json
{
  "type": "object",
  "required": ["request_id", "error"],
  "properties": {
    "request_id": { "type": "string" },
    "error": { "$ref": "#/components/schemas/ErrorBody" }
  }
}
```

### 2.5 HealthResponse

```json
{
  "type": "object",
  "required": ["status", "app", "provider"],
  "properties": {
    "status": { "type": "string", "example": "ok" },
    "app": { "type": "string", "example": "llm-infer-api-lab" },
    "provider": { "type": "string", "enum": ["mock", "openai", "ollama"] }
  }
}
```

## 3. 엔드포인트 명세

## 3.1 `GET /health`

### 요청
- Body 없음

### 응답 (200)

```json
{
  "status": "ok",
  "app": "llm-infer-api-lab",
  "provider": "mock"
}
```

---

## 3.2 `POST /infer`

### 요청 헤더
- `Content-Type: application/json`
- `x-request-id: <optional-string>` (선택)

### 요청 본문

```json
{
  "text": "FastAPI와 Docker로 LLM 추론 API를 만듭니다."
}
```

### 성공 응답 (200)

```json
{
  "output": "요약: FastAPI와 Docker로 LLM 추론 API를 만듭니다.",
  "request_id": "demo-001",
  "latency_ms": 51
}
```

### 에러 응답 공통 포맷

```json
{
  "request_id": "<request-id>",
  "error": {
    "code": "<ERROR_CODE>",
    "message": "<human-readable-message>"
  }
}
```

### 에러 케이스

- **400 EMPTY_INPUT**
  - 조건: `text`가 비어있거나 공백만 포함

```json
{
  "request_id": "f5f7...",
  "error": {
    "code": "EMPTY_INPUT",
    "message": "text is required"
  }
}
```

- **400 INPUT_TOO_LONG**
  - 조건: `len(text) > MAX_INPUT_CHARS`

```json
{
  "request_id": "f5f7...",
  "error": {
    "code": "INPUT_TOO_LONG",
    "message": "max 2000 chars"
  }
}
```

- **500 MODEL_CONFIG_ERROR**
  - 조건: provider 설정 오류 (예: OpenAI API 키 누락)

- **502 INFER_BACKEND_ERROR**
  - 조건: OpenAI/Ollama 백엔드 호출 실패, timeout, 연결 실패

- **500 INTERNAL_ERROR**
  - 조건: 기타 예기치 않은 내부 오류

## 4. Provider별 동작

- `LLM_PROVIDER=mock`
  - 내부 더미 로직으로 요약 문자열 반환

- `LLM_PROVIDER=openai`
  - OpenAI Chat Completions API 사용
  - 필요 환경변수: `OPENAI_API_KEY`, `OPENAI_MODEL`(선택), `OPENAI_BASE_URL`(선택)

- `LLM_PROVIDER=ollama`
  - `POST {OLLAMA_BASE_URL}/api/generate` 호출 (`stream=false`)
  - 필요 환경변수: `OLLAMA_BASE_URL`, `OLLAMA_MODEL`
