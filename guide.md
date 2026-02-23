좋아요. 2부 실습은 **“클론 → 실행 → curl 테스트 → Docker 빌드/런”**이 매끄럽게 돌아가야 하니까, 레포를 **실습 템플릿(완성형)**으로 미리 만들어두는 게 정답입니다. 아래대로 그대로 만들면 됩니다.

---

## 1) 레포 구조(권장)

```
llm-infer-api-lab/
  app/
    __init__.py
    main.py
    schemas.py
    model.py
    logging_utils.py
    config.py
  tests/
    test_health.py
  .env.example
  .gitignore
  Dockerfile
  README.md
  requirements.txt
```

* `schemas.py`: **API 계약(입출력/에러 포맷)**
* `model.py`: **infer 래퍼(교체 가능)**
* `main.py`: **FastAPI 라우팅 + latency/request_id + 예외 처리**
* `logging_utils.py`: **구조화 로그(JSON 한 줄)**
* `config.py`: **환경변수(입력 길이/timeout 등)**
* `Dockerfile`: **재현성**
* `README.md`: **실습 진행서(강사용/수강생용)**

---

## 2) 파일 내용(그대로 복붙)

### `requirements.txt`

```txt
fastapi==0.115.0
uvicorn[standard]==0.30.6
pydantic==2.9.2
python-dotenv==1.0.1
```

### `.env.example`

```env
# Copy to .env if you want to override defaults
APP_NAME=llm-infer-api-lab
MAX_INPUT_CHARS=2000
INFER_TIMEOUT_MS=8000
LOG_LEVEL=INFO
```

### `.gitignore`

```gitignore
__pycache__/
*.pyc
.venv/
.env
.DS_Store
.idea/
.vscode/
.pytest_cache/
```

### `app/__init__.py`

```python
# empty
```

### `app/schemas.py`

```python
from pydantic import BaseModel, Field


class InferRequest(BaseModel):
    text: str = Field(..., description="Input text to infer on")


class ErrorBody(BaseModel):
    code: str
    message: str


class InferResponse(BaseModel):
    output: str
    request_id: str
    latency_ms: int


class ErrorResponse(BaseModel):
    request_id: str
    error: ErrorBody
```

### `app/config.py`

```python
import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    app_name: str = os.getenv("APP_NAME", "llm-infer-api-lab")
    max_input_chars: int = int(os.getenv("MAX_INPUT_CHARS", "2000"))
    infer_timeout_ms: int = int(os.getenv("INFER_TIMEOUT_MS", "8000"))
    log_level: str = os.getenv("LOG_LEVEL", "INFO")


settings = Settings()
```

### `app/logging_utils.py`

```python
import json
import logging
import sys
from datetime import datetime, timezone
from typing import Any, Dict


def setup_logger(level: str) -> logging.Logger:
    logger = logging.getLogger("app")
    if logger.handlers:
        return logger  # already configured

    logger.setLevel(level.upper())

    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(level.upper())
    formatter = logging.Formatter("%(message)s")  # emit raw JSON line
    handler.setFormatter(formatter)

    logger.addHandler(handler)
    logger.propagate = False
    return logger


def log_json(logger: logging.Logger, payload: Dict[str, Any]) -> None:
    payload = {
        "ts": datetime.now(timezone.utc).isoformat(),
        **payload,
    }
    logger.info(json.dumps(payload, ensure_ascii=False))
```

### `app/model.py`

```python
import time


class ModelClient:
    """
    실습용 '모델' 래퍼.
    - 나중에 외부 LLM API 호출, RAG, 프롬프트 체인으로 쉽게 교체 가능
    """

    def infer(self, text: str) -> str:
        # 실습에서는 더미 처리 (느린 척)
        time.sleep(0.05)

        # 간단한 변환: "요약:" prefix
        trimmed = text.strip()
        if len(trimmed) > 200:
            trimmed = trimmed[:200] + "..."
        return f"요약: {trimmed}"
```

### `app/main.py`

```python
import time
import uuid
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.config import settings
from app.logging_utils import setup_logger, log_json
from app.model import ModelClient
from app.schemas import InferRequest, InferResponse, ErrorResponse

logger = setup_logger(settings.log_level)
model = ModelClient()

app = FastAPI(title=settings.app_name)


@app.get("/health")
def health():
    return {"status": "ok", "app": settings.app_name}


@app.post("/infer", response_model=InferResponse, responses={400: {"model": ErrorResponse}, 500: {"model": ErrorResponse}})
async def infer(req: InferRequest, request: Request):
    request_id = request.headers.get("x-request-id") or str(uuid.uuid4())
    start = time.perf_counter()

    text = (req.text or "").strip()

    # 입력 검증
    if not text:
        latency_ms = int((time.perf_counter() - start) * 1000)
        body = {"request_id": request_id, "error": {"code": "EMPTY_INPUT", "message": "text is required"}}
        log_json(logger, {
            "event": "infer",
            "request_id": request_id,
            "status": 400,
            "latency_ms": latency_ms,
            "input_len": 0,
            "error_code": "EMPTY_INPUT",
        })
        return JSONResponse(status_code=400, content=body)

    if len(text) > settings.max_input_chars:
        latency_ms = int((time.perf_counter() - start) * 1000)
        body = {
            "request_id": request_id,
            "error": {"code": "INPUT_TOO_LONG", "message": f"max {settings.max_input_chars} chars"},
        }
        log_json(logger, {
            "event": "infer",
            "request_id": request_id,
            "status": 400,
            "latency_ms": latency_ms,
            "input_len": len(text),
            "error_code": "INPUT_TOO_LONG",
        })
        return JSONResponse(status_code=400, content=body)

    # 추론 실행(실습에서는 동기 함수 호출)
    try:
        output = model.infer(text)
        latency_ms = int((time.perf_counter() - start) * 1000)

        log_json(logger, {
            "event": "infer",
            "request_id": request_id,
            "status": 200,
            "latency_ms": latency_ms,
            "input_len": len(text),
        })

        return InferResponse(output=output, request_id=request_id, latency_ms=latency_ms)

    except Exception as e:
        latency_ms = int((time.perf_counter() - start) * 1000)
        body = {"request_id": request_id, "error": {"code": "INTERNAL_ERROR", "message": "unexpected error"}}

        log_json(logger, {
            "event": "infer",
            "request_id": request_id,
            "status": 500,
            "latency_ms": latency_ms,
            "input_len": len(text),
            "error_code": "INTERNAL_ERROR",
            "error": str(e),
        })
        return JSONResponse(status_code=500, content=body)
```

### `tests/test_health.py` (옵션: “프로젝트스러움”)

```python
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"
```

### `Dockerfile`

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY app ./app

EXPOSE 8000

# Production-ish default
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### `README.md` (실습 진행서: 강의용)

````md
# llm-infer-api-lab

2부 실습 목표: FastAPI로 `POST /infer`, `GET /health`를 만들고 Docker로 재현 가능한 형태로 패키징하기.

## 0) 사전 준비
- Python 3.10+ 권장
- (선택) Docker Desktop 설치

## 1) 로컬 실행
```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt

uvicorn app.main:app --reload --port 8000
````

### health 체크

```bash
curl -s http://127.0.0.1:8000/health | jq
```

### infer 호출

```bash
curl -s http://127.0.0.1:8000/infer \
  -H "Content-Type: application/json" \
  -H "x-request-id: demo-001" \
  -d '{"text":"FastAPI와 Docker로 LLM 추론 API를 만듭니다."}' | jq
```

### 에러 케이스(빈 입력)

```bash
curl -s http://127.0.0.1:8000/infer \
  -H "Content-Type: application/json" \
  -d '{"text":"   "}' | jq
```

## 2) (옵션) 환경변수

`.env.example`을 참고해서 `.env`로 복사 후 값 수정.

## 3) Docker 빌드/실행

```bash
docker build -t llm-infer-api-lab:latest .
docker run --rm -p 8000:8000 llm-infer-api-lab:latest
```

## 4) 실습 체크포인트

* [ ] `/health` 200 OK
* [ ] `/infer` 200 OK + `request_id`, `latency_ms` 포함
* [ ] 빈 입력은 400 + `error.code/message`
* [ ] Docker run 후에도 동일하게 동작

````

---

## 3) 강의 진행 흐름(2부 운영용 “큐시트”)
수강생이 헤매지 않게 “완료 기준”을 단계별로 선언하세요.

1) **클론 & 로컬 실행**
- 체크: `GET /health`가 200이면 통과  
- 채팅: “health OK면 1”

2) **/infer 성공**
- 체크: `output, request_id, latency_ms`가 JSON으로 오면 통과  
- 채팅: “infer OK면 2”

3) **에러 포맷 확인**
- 체크: 빈 입력 400 + `error.code/message` 통과  
- 채팅: “에러 포맷 OK면 3”

4) **Docker 빌드/런**
- 체크: docker run 후에도 health/infer 동일  
- 채팅: “Docker OK면 4”

---

## 4) GitHub에 레포 만들고 푸시하는 명령(강사용)
GitHub에서 빈 레포 하나 만든 뒤(예: `llm-infer-api-lab`) 로컬에서:

```bash
git init
git add .
git commit -m "init: fastapi infer api lab template"

git branch -M main
git remote add origin https://github.com/<YOUR_ID>/llm-infer-api-lab.git
git push -u origin main
````

---

## 5) 강의 품질을 확 올리는 “강사용 장치” 3개

* **태그 커밋 준비**: 실습 중간에 막히는 사람을 위해 단계별 태그

  * `v0.1-health`
  * `v0.2-infer`
  * `v0.3-docker`
* **브랜치 전략**: `start-here`(빈칸) vs `solution`(완성본)
* **릴리즈**: 강의 직전 GitHub Releases에 zip 올려두면 네트워크 이슈에도 대응 가능

---

원하면, 위 템플릿을 **“수강생용 빈칸 버전(start-here)”**으로도 만들어드릴게요.
예: `model.py`는 TODO로 비워두고, `main.py`의 입력검증/로깅/latency도 TODO로 둬서 **실습 손맛**이 나게 구성할 수 있습니다.
