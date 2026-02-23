# llm-infer-api-lab

`guide.md` 템플릿을 기반으로 만든 FastAPI 실습 프로젝트입니다.

- `GET /health`
- `POST /infer`
- `request_id`, `latency_ms`, 표준 에러 포맷
- LLM provider 지원: `mock`, `openai`, `ollama`

## 문서

- 요구사항 문서: [`docs/requirements.md`](docs/requirements.md)
- API 스키마 문서: [`docs/api-schema.md`](docs/api-schema.md)
- OpenAPI 원본(JSON): [`docs/openapi.json`](docs/openapi.json)

## 0) 사전 준비

- Python 3.10+
- (선택) Docker

## 1) 로컬 실행

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt

uvicorn app.main:app --reload --port 8000
```

## 2) API 테스트

### health

```bash
curl -s http://127.0.0.1:8000/health | jq
```

### infer

```bash
curl -s http://127.0.0.1:8000/infer \
  -H "Content-Type: application/json" \
  -H "x-request-id: demo-001" \
  -d '{"text":"FastAPI와 Docker로 LLM 추론 API를 만듭니다."}' | jq
```

## 3) 환경변수

`.env.example`를 `.env`로 복사해서 사용하세요.

```bash
cp .env.example .env
```

### 공통

- `APP_NAME`
- `MAX_INPUT_CHARS`
- `INFER_TIMEOUT_MS`
- `LOG_LEVEL`
- `LLM_PROVIDER=mock|openai|ollama`

### OpenAI 사용

```env
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o-mini
# 필요 시 커스텀 베이스 URL
OPENAI_BASE_URL=https://api.openai.com/v1
```

### Ollama 사용

```env
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.1
```

Ollama 실행 예시:

```bash
ollama run llama3.1
```

## 4) 테스트 실행

```bash
pytest -q
```

## 5) Docker 빌드/실행

```bash
docker build -t llm-infer-api-lab:latest .
docker run --rm -p 8000:8000 llm-infer-api-lab:latest
```

## 6) 체크포인트

- [ ] `/health` 200 OK
- [ ] `/infer` 200 OK + `request_id`, `latency_ms`
- [ ] 빈 입력 400 + `error.code/message`
- [ ] OpenAI / Ollama 연결 확인
- [ ] Docker 실행 후 동일 동작
