# 요구사항 명세서 (Requirements Specification)

## 1. 목적

본 프로젝트는 FastAPI 기반의 LLM 추론 API 템플릿을 제공한다. 실습 환경에서 빠르게 실행/검증 가능해야 하며,
동일한 API 계약으로 `mock`, `OpenAI`, `Ollama` 백엔드를 교체할 수 있어야 한다.

## 2. 범위

- API 엔드포인트 제공: `GET /health`, `POST /infer`
- 입력 검증 및 표준 에러 포맷 제공
- 요청 추적(`request_id`) 및 지연시간(`latency_ms`) 반환
- 구조화 로그(JSON line) 출력
- Docker 기반 실행 재현성 보장

## 3. 기능 요구사항 (Functional Requirements)

- **FR-01 Health Check**
  - `GET /health`는 200 OK를 반환해야 한다.
  - 응답에는 `status`, `app`, `provider` 필드가 포함되어야 한다.

- **FR-02 Inference API**
  - `POST /infer`는 JSON 본문 `{"text": "..."}`를 입력받아 결과를 반환해야 한다.
  - 정상 응답은 `output`, `request_id`, `latency_ms`를 포함해야 한다.

- **FR-03 입력 검증**
  - 빈 문자열(공백 포함)은 400과 `EMPTY_INPUT` 에러를 반환해야 한다.
  - `MAX_INPUT_CHARS`를 초과하면 400과 `INPUT_TOO_LONG` 에러를 반환해야 한다.

- **FR-04 요청 식별자 처리**
  - 요청 헤더 `x-request-id`가 있으면 해당 값을 사용해야 한다.
  - 없으면 서버가 UUID를 생성해야 한다.

- **FR-05 Provider 선택**
  - `LLM_PROVIDER` 환경변수로 `mock|openai|ollama`를 선택할 수 있어야 한다.
  - 기본값은 `mock`이어야 한다.

- **FR-06 OpenAI 연동**
  - `LLM_PROVIDER=openai`일 때 OpenAI API 호출을 수행해야 한다.
  - 필수 설정(`OPENAI_API_KEY`) 누락 시 구성 오류를 반환해야 한다.

- **FR-07 Ollama 연동**
  - `LLM_PROVIDER=ollama`일 때 `OLLAMA_BASE_URL`의 `/api/generate`를 호출해야 한다.
  - 응답 본문의 `response` 필드를 추론 결과로 사용해야 한다.

- **FR-08 Timeout 적용**
  - 백엔드 호출 timeout은 `INFER_TIMEOUT_MS`를 기준으로 적용해야 한다.

- **FR-09 구조화 로깅**
  - 각 추론 요청 결과는 JSON line 로그로 기록되어야 한다.
  - 최소 `event`, `request_id`, `status`, `latency_ms`, `input_len`, `provider` 필드를 포함해야 한다.

## 4. 비기능 요구사항 (Non-Functional Requirements)

- **NFR-01 재현성**: 로컬 실행과 Docker 실행에서 동일한 API 동작을 보장한다.
- **NFR-02 확장성**: `ModelClient` 구조를 통해 새로운 provider 추가가 쉬워야 한다.
- **NFR-03 단순성**: 실습 목적에 맞게 최소 의존성과 명확한 구조를 유지한다.
- **NFR-04 관측성**: 요청 단위 추적 및 지연시간 측정이 가능해야 한다.

## 5. 환경변수 요구사항

| 변수명 | 기본값 | 설명 |
|---|---|---|
| `APP_NAME` | `llm-infer-api-lab` | FastAPI 앱 이름 |
| `MAX_INPUT_CHARS` | `2000` | 입력 최대 길이 |
| `INFER_TIMEOUT_MS` | `8000` | 추론 timeout(ms) |
| `LOG_LEVEL` | `INFO` | 로그 레벨 |
| `LLM_PROVIDER` | `mock` | provider 선택(`mock/openai/ollama`) |
| `OPENAI_API_KEY` | `` | OpenAI API 키 |
| `OPENAI_MODEL` | `gpt-4o-mini` | OpenAI 모델명 |
| `OPENAI_BASE_URL` | `https://api.openai.com/v1` | OpenAI base URL |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama 서버 URL |
| `OLLAMA_MODEL` | `llama3.1` | Ollama 모델명 |

## 6. 수용 기준 (Acceptance Criteria)

- [ ] `/health`가 200과 필수 필드(`status`, `app`, `provider`)를 반환한다.
- [ ] `/infer` 성공 시 `output`, `request_id`, `latency_ms`를 반환한다.
- [ ] 빈 입력 시 400 + `EMPTY_INPUT`을 반환한다.
- [ ] 길이 초과 시 400 + `INPUT_TOO_LONG`을 반환한다.
- [ ] `LLM_PROVIDER=openai` 환경에서 OpenAI 호출이 가능하다.
- [ ] `LLM_PROVIDER=ollama` 환경에서 Ollama 호출이 가능하다.
- [ ] `pytest` 테스트가 통과한다.
