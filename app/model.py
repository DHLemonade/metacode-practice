import json
import time
from typing import Any, Dict, Iterable, Iterator, List, Optional

import httpx

from app.config import settings


class ModelConfigError(RuntimeError):
    pass


class ModelInferenceError(RuntimeError):
    pass


class ModelClient:
    """
    모델 래퍼 (provider 교체 가능)
    - ollama: 기본/실서비스 경로
    - mock: 테스트/오프라인 실습용
    """

    def __init__(self) -> None:
        self.provider = settings.llm_provider
        self.timeout_s = max(settings.infer_timeout_ms, 1) / 1000

        if self.provider not in {"ollama", "mock"}:
            raise ModelConfigError("LLM_PROVIDER must be one of: ollama, mock")

    def resolve_model_name(self, requested_model: Optional[str] = None) -> str:
        if requested_model:
            return requested_model
        if self.provider == "ollama":
            return settings.ollama_model
        return "mock-model"

    def list_models(self) -> List[str]:
        return [self.resolve_model_name()]

    def infer(self, text: str) -> str:
        if self.provider == "mock":
            return self._infer_mock(text)

        summary_messages = [
            {"role": "system", "content": "You are a concise assistant. Summarize the user text in Korean."},
            {"role": "user", "content": text},
        ]
        return self.chat(summary_messages)

    def chat(
        self,
        messages: Iterable[Dict[str, Any]],
        *,
        temperature: Optional[float] = 0.2,
        model_name: Optional[str] = None,
        max_tokens: Optional[int] = None,
    ) -> str:
        prepared_messages = self._prepare_messages(messages)
        resolved_model = self.resolve_model_name(model_name)

        if self.provider == "mock":
            return self._chat_mock(prepared_messages, resolved_model)

        return self._chat_ollama(prepared_messages, resolved_model, temperature, max_tokens)

    def chat_stream(
        self,
        messages: Iterable[Dict[str, Any]],
        *,
        temperature: Optional[float] = 0.2,
        model_name: Optional[str] = None,
        max_tokens: Optional[int] = None,
    ) -> Iterator[str]:
        prepared_messages = self._prepare_messages(messages)
        resolved_model = self.resolve_model_name(model_name)

        if self.provider == "mock":
            yield from self._chat_mock_stream(prepared_messages, resolved_model)
            return

        yield from self._chat_ollama_stream(prepared_messages, resolved_model, temperature, max_tokens)

    def _infer_mock(self, text: str) -> str:
        time.sleep(0.05)
        trimmed = text.strip()
        if len(trimmed) > 200:
            trimmed = trimmed[:200] + "..."
        return f"요약: {trimmed}"

    def _chat_mock(self, messages: List[Dict[str, str]], model_name: str) -> str:
        last_user = self._find_last_user_message(messages)
        base = last_user or "안녕하세요. 질문을 입력해 주세요."
        return f"[{model_name}] {base}"

    def _chat_mock_stream(self, messages: List[Dict[str, str]], model_name: str) -> Iterator[str]:
        content = self._chat_mock(messages, model_name)
        for chunk in self._chunk_text(content, chunk_size=20):
            time.sleep(0.01)
            yield chunk

    def _chat_ollama(
        self,
        messages: List[Dict[str, str]],
        model_name: str,
        temperature: Optional[float],
        max_tokens: Optional[int],
    ) -> str:
        url = f"{settings.ollama_base_url.rstrip('/')}/api/chat"
        payload: Dict[str, Any] = {
            "model": model_name,
            "messages": messages,
            "stream": False,
        }

        options: Dict[str, Any] = {}
        if temperature is not None:
            options["temperature"] = temperature
        if max_tokens is not None:
            options["num_predict"] = max_tokens
        if options:
            payload["options"] = options

        try:
            with httpx.Client(timeout=self.timeout_s) as client:
                response = client.post(url, json=payload)
                response.raise_for_status()
                data = response.json()

            content = (data.get("message", {}).get("content") or "").strip()
            if not content:
                raise ModelInferenceError("empty response from Ollama")
            return content
        except ModelInferenceError:
            raise
        except Exception as e:
            raise ModelInferenceError(f"ollama inference failed: {e}") from e

    def _chat_ollama_stream(
        self,
        messages: List[Dict[str, str]],
        model_name: str,
        temperature: Optional[float],
        max_tokens: Optional[int],
    ) -> Iterator[str]:
        url = f"{settings.ollama_base_url.rstrip('/')}/api/chat"
        payload: Dict[str, Any] = {
            "model": model_name,
            "messages": messages,
            "stream": True,
        }

        options: Dict[str, Any] = {}
        if temperature is not None:
            options["temperature"] = temperature
        if max_tokens is not None:
            options["num_predict"] = max_tokens
        if options:
            payload["options"] = options

        try:
            with httpx.Client(timeout=self.timeout_s) as client:
                with client.stream("POST", url, json=payload) as response:
                    response.raise_for_status()
                    for line in response.iter_lines():
                        if not line:
                            continue
                        data = json.loads(line)
                        text = (data.get("message", {}).get("content") or "")
                        if text:
                            yield text
                        if data.get("done"):
                            break
        except Exception as e:
            raise ModelInferenceError(f"ollama stream inference failed: {e}") from e

    def _prepare_messages(self, messages: Iterable[Dict[str, Any]]) -> List[Dict[str, str]]:
        prepared: List[Dict[str, str]] = []
        for message in messages:
            role = str(message.get("role", "user"))
            content = self._extract_text_content(message.get("content"))
            prepared.append({"role": role, "content": content})
        return prepared

    @staticmethod
    def _extract_text_content(content: Any) -> str:
        if content is None:
            return ""
        if isinstance(content, str):
            return content
        if isinstance(content, list):
            parts: List[str] = []
            for item in content:
                if isinstance(item, dict):
                    if item.get("type") == "text" and "text" in item:
                        parts.append(str(item.get("text", "")))
                    elif "content" in item:
                        parts.append(str(item.get("content", "")))
                else:
                    parts.append(str(item))
            return "\n".join([part for part in parts if part])
        return str(content)

    @staticmethod
    def _find_last_user_message(messages: List[Dict[str, str]]) -> str:
        for message in reversed(messages):
            if message.get("role") == "user" and message.get("content"):
                return message["content"].strip()
        return ""

    @staticmethod
    def _chunk_text(text: str, chunk_size: int = 20) -> Iterator[str]:
        for idx in range(0, len(text), chunk_size):
            yield text[idx : idx + chunk_size]
