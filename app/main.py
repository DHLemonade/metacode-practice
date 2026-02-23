import time
import uuid
from typing import Optional

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.config import settings
from app.logging_utils import log_json, setup_logger
from app.model import ModelClient, ModelConfigError, ModelInferenceError
from app.schemas import ErrorResponse, InferRequest, InferResponse

logger = setup_logger(settings.log_level)
model = ModelClient()

app = FastAPI(title=settings.app_name)


@app.get("/health")
def health():
    return {
        "status": "ok",
        "app": settings.app_name,
        "provider": settings.llm_provider,
    }


def error_response(
    *,
    status_code: int,
    request_id: str,
    error_code: str,
    message: str,
    latency_ms: int,
    input_len: int,
    raw_error: Optional[str] = None,
) -> JSONResponse:
    body = {
        "request_id": request_id,
        "error": {
            "code": error_code,
            "message": message,
        },
    }

    log_payload = {
        "event": "infer",
        "request_id": request_id,
        "status": status_code,
        "latency_ms": latency_ms,
        "input_len": input_len,
        "provider": settings.llm_provider,
        "error_code": error_code,
    }
    if raw_error:
        log_payload["error"] = raw_error

    log_json(logger, log_payload)

    return JSONResponse(status_code=status_code, content=body)


@app.post(
    "/infer",
    response_model=InferResponse,
    responses={
        400: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
        502: {"model": ErrorResponse},
    },
)
async def infer(req: InferRequest, request: Request):
    request_id = request.headers.get("x-request-id") or str(uuid.uuid4())
    start = time.perf_counter()

    text = (req.text or "").strip()

    if not text:
        latency_ms = int((time.perf_counter() - start) * 1000)
        return error_response(
            status_code=400,
            request_id=request_id,
            error_code="EMPTY_INPUT",
            message="text is required",
            latency_ms=latency_ms,
            input_len=0,
        )

    if len(text) > settings.max_input_chars:
        latency_ms = int((time.perf_counter() - start) * 1000)
        return error_response(
            status_code=400,
            request_id=request_id,
            error_code="INPUT_TOO_LONG",
            message=f"max {settings.max_input_chars} chars",
            latency_ms=latency_ms,
            input_len=len(text),
        )

    try:
        output = model.infer(text)
        latency_ms = int((time.perf_counter() - start) * 1000)

        log_json(
            logger,
            {
                "event": "infer",
                "request_id": request_id,
                "status": 200,
                "latency_ms": latency_ms,
                "input_len": len(text),
                "provider": settings.llm_provider,
            },
        )

        return InferResponse(output=output, request_id=request_id, latency_ms=latency_ms)

    except ModelConfigError as e:
        latency_ms = int((time.perf_counter() - start) * 1000)
        return error_response(
            status_code=500,
            request_id=request_id,
            error_code="MODEL_CONFIG_ERROR",
            message=str(e),
            latency_ms=latency_ms,
            input_len=len(text),
            raw_error=str(e),
        )

    except ModelInferenceError as e:
        latency_ms = int((time.perf_counter() - start) * 1000)
        return error_response(
            status_code=502,
            request_id=request_id,
            error_code="INFER_BACKEND_ERROR",
            message="inference backend request failed",
            latency_ms=latency_ms,
            input_len=len(text),
            raw_error=str(e),
        )

    except Exception as e:
        latency_ms = int((time.perf_counter() - start) * 1000)
        return error_response(
            status_code=500,
            request_id=request_id,
            error_code="INTERNAL_ERROR",
            message="unexpected error",
            latency_ms=latency_ms,
            input_len=len(text),
            raw_error=str(e),
        )
