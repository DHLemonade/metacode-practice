# metacode-practice

메타코드 강의 실습 세션 전용 FastAPI + Ollama + Open WebUI 프로젝트입니다.

- `GET /health`
- `POST /infer`
- OpenAI compatible endpoint: `GET /v1/models`, `POST /v1/chat/completions`
- 백엔드 모델 연결: `ollama` (실사용), `mock` (테스트)

## 문서

- 요구사항 문서: `[docs/requirements.md](docs/requirements.md)`
- API 스키마 문서: `[docs/api-schema.md](docs/api-schema.md)`
- OpenAPI 원본(JSON): `[docs/openapi.json](docs/openapi.json)`

## 프로젝트 구조

```
metacode-pratice/
├── app/
│   ├── main.py          ← FastAPI 라우터 (엔드포인트 정의)
│   ├── schemas.py       ← Pydantic 스키마 (API 계약)
│   ├── model.py         ← 모델 클라이언트 (mock / ollama)
│   ├── config.py        ← 환경변수 설정
│   └── logging_utils.py ← 구조화 로그 유틸
├── tests/
│   └── test_api.py      ← 테스트 코드
├── docs/
│   ├── requirements.md  ← 요구사항 명세서
│   └── api-schema.md    ← API 스키마 문서
├── Dockerfile           ← Docker 패키징
├── docker-compose.yml   ← 풀스택 실행
├── pyproject.toml       ← 의존성 관리
└── .env.example         ← 환경변수 템플릿
```
```

## 0) 사전 준비

- Python 3.10+
- uv ([https://docs.astral.sh/uv/](https://docs.astral.sh/uv/))
- Docker / Docker Compose (옵션)

### 0-1. Python 확인

```bash
python3 --version
```

권장: `Python 3.10` 이상

### 0-2. uv 설치 및 확인

공식 설치 가이드: [https://docs.astral.sh/uv/getting-started/installation/](https://docs.astral.sh/uv/getting-started/installation/)

macOS/Linux 예시:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

설치 후 버전 확인:

```bash
uv --version
```

### 0-3. Docker / Docker Compose 설치 및 확인

- Docker Desktop(권장) 또는 Docker Engine + Compose Plugin 설치
- 설치 후 아래 명령으로 확인

```bash
docker --version
docker compose version
```

정상 출력이 나오면 `docker compose up -d --build`를 바로 실행할 수 있습니다.

## 1) 로컬 실행

```bash
cp .env.example .env
uv sync
uv run uvicorn app.main:app --reload --port 8000
```

## 2) API 테스트

```bash
curl -s http://127.0.0.1:8000/health | jq

curl -s http://127.0.0.1:8000/infer \
  -H "Content-Type: application/json" \
  -H "x-request-id: demo-001" \
  -d '{"text":"FastAPI와 Docker로 LLM 추론 API를 만듭니다."}' | jq

curl -s http://127.0.0.1:8000/v1/models | jq

curl -s http://127.0.0.1:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model":"llama3.2:3b",
    "messages":[{"role":"user","content":"안녕! 간단히 자기소개 해줘"}]
  }' | jq
```

## 3) 환경변수

```env
APP_NAME=metacode-practice
MAX_INPUT_CHARS=2000
INFER_TIMEOUT_MS=8000
LOG_LEVEL=INFO

# mock | ollama
LLM_PROVIDER=ollama

OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.2:3b
```

## 4) 테스트

```bash
uv run pytest -q
```

## 5) Docker Compose (Ollama + Backend + Open WebUI)

### 실행

```bash
docker compose up -d --build
```

### Ollama 모델 다운로드 (최초 1회)

```bash
docker compose exec ollama ollama pull llama3.2:3b
```

### 접속

- Backend API: [http://localhost:8000](http://localhost:8000)
- Open WebUI: [http://localhost:3330](http://localhost:3330)

`docker-compose.yml`에서 Open WebUI는 이미 아래 OpenAI-compatible endpoint로 연결되도록 설정되어 있습니다.

- Base URL: `http://backend:8000/v1`
- API Key: `dummy-key`

## 6) 체크포인트

- `/health` 200 OK
- `/infer` 200 OK + `request_id`, `latency_ms`
- `/v1/models` 동작
- `/v1/chat/completions` non-stream/stream 동작
- Open WebUI에서 챗봇 응답 확인

