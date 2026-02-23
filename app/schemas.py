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
