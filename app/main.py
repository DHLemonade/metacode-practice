import json
import time
import uuid
from typing import Any, Dict, Optional

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, StreamingResponse

from app.config import settings
from app.logging_utils import log_json, setup_logger
from app.model import ModelClient, ModelConfigError, ModelInferenceError
from app.schemas import (
    ChatCompletionChoice,
    ChatCompletionChoiceMessage,
    ChatCompletionRequest,
    ChatCompletionResponse,
    CompletionUsage,
    ErrorResponse,
    InferRequest,
    InferResponse,
    OpenAICompatibleErrorResponse,
    OpenAIModelListResponse,
    OpenAIModelObject,
)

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


def get_request_id(request: Request) -> str:
    return request.headers.get("x-request-id") or str(uuid.uuid4())


def build_response_headers(request_id: str, latency_ms: Optional[int] = None) -> Dict[str, str]:
    headers = {"x-request-id": request_id}
    if latency_ms is not None:
        headers["x-latency-ms"] = str(latency_ms)
    return headers


def truncate_for_log(text: str, max_chars: int = 200) -> str:
    normalized = (text or "").replace("\n", "\\n")
    if len(normalized) <= max_chars:
        return normalized
    return f"{normalized[:max_chars]}..."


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
    return JSONResponse(
        status_code=status_code,
        content=body,
        headers=build_response_headers(request_id=request_id, latency_ms=latency_ms),
    )


def openai_error_response(
    *,
    status_code: int,
    request_id: str,
    message: str,
    code: str,
    error_type: str = "invalid_request_error",
    latency_ms: Optional[int] = None,
    raw_error: Optional[str] = None,
) -> JSONResponse:
    body = {
        "error": {
            "message": message,
            "type": error_type,
            "param": None,
            "code": code,
        }
    }

    payload = {
        "event": "chat_completion",
        "request_id": request_id,
        "status": status_code,
        "provider": settings.llm_provider,
        "error_code": code,
    }
    if latency_ms is not None:
        payload["latency_ms"] = latency_ms
    if raw_error:
        payload["error"] = raw_error
    log_json(logger, payload)

    return JSONResponse(
        status_code=status_code,
        content=body,
        headers=build_response_headers(request_id=request_id, latency_ms=latency_ms),
    )


def _extract_text(content: Any) -> str:
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        texts = []
        for item in content:
            if isinstance(item, dict) and item.get("type") == "text":
                texts.append(str(item.get("text", "")))
            elif isinstance(item, dict) and "content" in item:
                texts.append(str(item.get("content", "")))
            else:
                texts.append(str(item))
        return "\n".join([text for text in texts if text])
    return str(content)


def _estimate_tokens(text: str) -> int:
    if not text:
        return 0
    return max(1, len(text) // 4)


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
    request_id = get_request_id(request)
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
                "response_len": len(output),
                "response_preview": truncate_for_log(output),
            },
        )
        response_payload = InferResponse(output=output, request_id=request_id, latency_ms=latency_ms)
        return JSONResponse(
            status_code=200,
            content=response_payload.model_dump(),
            headers=build_response_headers(request_id=request_id, latency_ms=latency_ms),
        )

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


@app.get("/v1/models", response_model=OpenAIModelListResponse)
def list_models(request: Request):
    request_id = get_request_id(request)

    model_objects = [
        OpenAIModelObject(
            id=model_name,
            created=int(time.time()),
            owned_by=settings.llm_provider,
        )
        for model_name in model.list_models()
    ]

    log_json(
        logger,
        {
            "event": "models",
            "request_id": request_id,
            "status": 200,
            "provider": settings.llm_provider,
            "model_count": len(model_objects),
        },
    )

    return OpenAIModelListResponse(data=model_objects)


@app.post(
    "/v1/chat/completions",
    response_model=ChatCompletionResponse,
    responses={
        400: {"model": OpenAICompatibleErrorResponse},
        500: {"model": OpenAICompatibleErrorResponse},
        502: {"model": OpenAICompatibleErrorResponse},
    },
)
async def chat_completions(req: ChatCompletionRequest, request: Request):
    request_id = get_request_id(request)
    start = time.perf_counter()

    if not req.messages:
        latency_ms = int((time.perf_counter() - start) * 1000)
        return openai_error_response(
            status_code=400,
            request_id=request_id,
            message="messages is required",
            code="empty_messages",
            latency_ms=latency_ms,
        )

    raw_messages = [message.model_dump(exclude_none=True) for message in req.messages]
    prompt_tokens = sum(_estimate_tokens(_extract_text(message.get("content"))) for message in raw_messages)
    completion_id = f"chatcmpl-{uuid.uuid4().hex}"
    created = int(time.time())
    selected_model = model.resolve_model_name(req.model)
    temperature = req.temperature if req.temperature is not None else 0.2

    if req.stream:
        def stream_events():
            status = 200
            output_parts = []
            try:
                first_chunk = {
                    "id": completion_id,
                    "object": "chat.completion.chunk",
                    "created": created,
                    "model": selected_model,
                    "choices": [
                        {
                            "index": 0,
                            "delta": {"role": "assistant"},
                            "finish_reason": None,
                        }
                    ],
                }
                yield f"data: {json.dumps(first_chunk, ensure_ascii=False)}\n\n"

                for text_chunk in model.chat_stream(
                    raw_messages,
                    temperature=temperature,
                    model_name=req.model,
                    max_tokens=req.max_tokens,
                ):
                    output_parts.append(text_chunk)
                    chunk = {
                        "id": completion_id,
                        "object": "chat.completion.chunk",
                        "created": created,
                        "model": selected_model,
                        "choices": [
                            {
                                "index": 0,
                                "delta": {"content": text_chunk},
                                "finish_reason": None,
                            }
                        ],
                    }
                    yield f"data: {json.dumps(chunk, ensure_ascii=False)}\n\n"

                end_chunk = {
                    "id": completion_id,
                    "object": "chat.completion.chunk",
                    "created": created,
                    "model": selected_model,
                    "choices": [
                        {
                            "index": 0,
                            "delta": {},
                            "finish_reason": "stop",
                        }
                    ],
                }
                yield f"data: {json.dumps(end_chunk, ensure_ascii=False)}\n\n"
                yield "data: [DONE]\n\n"
            except Exception as e:
                status = 502
                error_payload = {
                    "error": {
                        "message": "streaming inference failed",
                        "type": "api_error",
                        "param": None,
                        "code": "stream_backend_error",
                    }
                }
                log_json(
                    logger,
                    {
                        "event": "chat_completion",
                        "request_id": request_id,
                        "status": status,
                        "provider": settings.llm_provider,
                        "stream": True,
                        "error": str(e),
                    },
                )
                yield f"data: {json.dumps(error_payload, ensure_ascii=False)}\n\n"
                yield "data: [DONE]\n\n"
            finally:
                latency_ms = int((time.perf_counter() - start) * 1000)
                completion_text = "".join(output_parts)
                log_json(
                    logger,
                    {
                        "event": "chat_completion",
                        "request_id": request_id,
                        "status": status,
                        "provider": settings.llm_provider,
                        "stream": True,
                        "latency_ms": latency_ms,
                        "prompt_tokens": prompt_tokens,
                        "completion_tokens": _estimate_tokens(completion_text),
                        "response_len": len(completion_text),
                        "response_preview": truncate_for_log(completion_text),
                    },
                )

        return StreamingResponse(
            stream_events(),
            media_type="text/event-stream",
            headers=build_response_headers(request_id=request_id),
        )

    try:
        completion_text = model.chat(
            raw_messages,
            temperature=temperature,
            model_name=req.model,
            max_tokens=req.max_tokens,
        )
        completion_tokens = _estimate_tokens(completion_text)
        usage = CompletionUsage(
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=prompt_tokens + completion_tokens,
        )

        latency_ms = int((time.perf_counter() - start) * 1000)
        log_json(
            logger,
            {
                "event": "chat_completion",
                "request_id": request_id,
                "status": 200,
                "provider": settings.llm_provider,
                "stream": False,
                "latency_ms": latency_ms,
                "prompt_tokens": usage.prompt_tokens,
                "completion_tokens": usage.completion_tokens,
                "model": selected_model,
                "response_len": len(completion_text),
                "response_preview": truncate_for_log(completion_text),
            },
        )

        response = ChatCompletionResponse(
            id=completion_id,
            created=created,
            model=selected_model,
            choices=[
                ChatCompletionChoice(
                    index=0,
                    message=ChatCompletionChoiceMessage(content=completion_text),
                    finish_reason="stop",
                )
            ],
            usage=usage,
        )
        return JSONResponse(
            status_code=200,
            content=response.model_dump(),
            headers=build_response_headers(request_id=request_id, latency_ms=latency_ms),
        )

    except ModelConfigError as e:
        latency_ms = int((time.perf_counter() - start) * 1000)
        return openai_error_response(
            status_code=500,
            request_id=request_id,
            message=str(e),
            code="model_config_error",
            error_type="server_error",
            latency_ms=latency_ms,
            raw_error=str(e),
        )

    except ModelInferenceError as e:
        latency_ms = int((time.perf_counter() - start) * 1000)
        return openai_error_response(
            status_code=502,
            request_id=request_id,
            message="inference backend request failed",
            code="inference_backend_error",
            error_type="api_error",
            latency_ms=latency_ms,
            raw_error=str(e),
        )

    except Exception as e:
        latency_ms = int((time.perf_counter() - start) * 1000)
        return openai_error_response(
            status_code=500,
            request_id=request_id,
            message="unexpected error",
            code="internal_error",
            error_type="server_error",
            latency_ms=latency_ms,
            raw_error=str(e),
        )
