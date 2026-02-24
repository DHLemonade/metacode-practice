from typing import List, Optional, Union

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


class OpenAIModelObject(BaseModel):
    id: str
    object: str = "model"
    created: int
    owned_by: str


class OpenAIModelListResponse(BaseModel):
    object: str = "list"
    data: List[OpenAIModelObject]


class ChatMessage(BaseModel):
    role: str
    content: Union[str, List[dict], None] = ""
    name: Optional[str] = None


class ChatCompletionRequest(BaseModel):
    model: Optional[str] = None
    messages: List[ChatMessage]
    temperature: Optional[float] = 0.2
    max_tokens: Optional[int] = None
    stream: bool = False
    user: Optional[str] = None


class ChatCompletionChoiceMessage(BaseModel):
    role: str = "assistant"
    content: str


class ChatCompletionChoice(BaseModel):
    index: int = 0
    message: ChatCompletionChoiceMessage
    finish_reason: str = "stop"


class CompletionUsage(BaseModel):
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int


class ChatCompletionResponse(BaseModel):
    id: str
    object: str = "chat.completion"
    created: int
    model: str
    choices: List[ChatCompletionChoice]
    usage: CompletionUsage


class OpenAICompatibleErrorBody(BaseModel):
    message: str
    type: str = "invalid_request_error"
    param: Optional[str] = None
    code: Optional[str] = None


class OpenAICompatibleErrorResponse(BaseModel):
    error: OpenAICompatibleErrorBody
