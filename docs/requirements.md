# 요구사항 명세서 (Requirements Specification)

## 1. 목적

본 프로젝트는 메타코드 강의 실습 세션용 FastAPI 기반 LLM 추론 API를 제공한다.
Open WebUI에서 OpenAI-compatible 방식으로 연결되며, 실제 모델 백엔드는 Ollama를 사용한다.

## 2. 범위

- API 엔드포인트: `GET /health`, `POST /infer`
- OpenAI-compatible 엔드포인트: `GET /v1/models`, `POST /v1/chat/completions`
- 입력 검증, 표준 에러 포맷, request_id/latency 제공
- 구조화 로그(JSON line)
- Docker Compose로 Ollama + Backend + Open WebUI 통합 실행
- 의존성 관리: `pyproject.toml` + `uv.lock`

## 3. 기능 요구사항 (Functional Requirements)

- **FR-01 Health Check**
  - `GET /health`는 200 OK
  - `status`, `app`, `provider` 포함

- **FR-02 Inference API**
  - `POST /infer` 입력: `{"text":"..."}`
  - 정상 응답: `output`, `request_id`, `latency_ms`

- **FR-03 입력 검증**
  - 빈 입력 → 400 `EMPTY_INPUT`
  - 길이 초과(`MAX_INPUT_CHARS`) → 400 `INPUT_TOO_LONG`

- **FR-04 모델 백엔드**
  - `LLM_PROVIDER=ollama`일 때 Ollama `/api/chat` 호출
  - `LLM_PROVIDER=mock`은 테스트/오프라인용으로 허용

- **FR-05 OpenAI-compatible 모델 목록**
  - `GET /v1/models`는 OpenAI 표준 호환 포맷 반환

- **FR-06 OpenAI-compatible 채팅**
  - `POST /v1/chat/completions`는 OpenAI 호환 요청/응답 구조 지원
  - `stream=true`일 때 SSE(`text/event-stream`) 지원

- **FR-07 Timeout 적용**
  - 백엔드 호출 timeout은 `INFER_TIMEOUT_MS` 기반

- **FR-08 Compose 통합 실행**
  - `docker compose up -d --build`로 3개 서비스(ollama/backend/open-webui) 실행 가능

## 4. 비기능 요구사항 (Non-Functional Requirements)

- **NFR-01 재현성**: 로컬/도커 환경에서 동일 동작
- **NFR-02 관측성**: 요청 단위 로깅 및 지연시간 측정
- **NFR-03 단순성**: 실습에 맞는 최소 구조 유지
- **NFR-04 도구 일관성**: 개발/테스트는 uv 기준
- **NFR-05 의존성 고정**: `uv.lock` 기반 잠금

## 5. 환경변수 요구사항

| 변수명 | 기본값 | 설명 |
|---|---|---|
| `APP_NAME` | `metacode-practice` | FastAPI 앱 이름 |
| `MAX_INPUT_CHARS` | `2000` | 입력 최대 길이 |
| `INFER_TIMEOUT_MS` | `8000` | 추론 timeout(ms) |
| `LOG_LEVEL` | `INFO` | 로그 레벨 |
| `LLM_PROVIDER` | `ollama` | `ollama` 또는 `mock` |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama 서버 URL |
| `OLLAMA_MODEL` | `llama3.2:3b` | Ollama 모델명 |

## 6. 수용 기준 (Acceptance Criteria)

- [ ] `/health`가 200 및 필수 필드 반환
- [ ] `/infer` 성공/실패 포맷이 계약대로 동작
- [ ] `/v1/models`가 OpenAI-compatible 모델 목록 반환
- [ ] `/v1/chat/completions` non-stream/stream 동작
- [ ] `LLM_PROVIDER=ollama`에서 Ollama 연동 동작
- [ ] `uv sync` + `uv run pytest -q` 통과
- [ ] Docker Compose에서 Open WebUI 채팅이 정상 응답
