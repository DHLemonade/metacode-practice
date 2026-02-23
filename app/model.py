import time

import httpx
from openai import OpenAI

from app.config import settings


class ModelConfigError(RuntimeError):
    pass


class ModelInferenceError(RuntimeError):
    pass


class ModelClient:
    """
    모델 래퍼 (provider 교체 가능)
    - mock: 실습 기본값
    - openai: OpenAI Chat Completions API
    - ollama: 로컬 Ollama /api/generate
    """

    def __init__(self) -> None:
        self.provider = settings.llm_provider
        self.timeout_s = max(settings.infer_timeout_ms, 1) / 1000

    def infer(self, text: str) -> str:
        if self.provider == "mock":
            return self._infer_mock(text)
        if self.provider == "openai":
            return self._infer_openai(text)
        if self.provider == "ollama":
            return self._infer_ollama(text)
        raise ModelConfigError(f"unsupported LLM_PROVIDER: {self.provider}")

    def _infer_mock(self, text: str) -> str:
        time.sleep(0.05)
        trimmed = text.strip()
        if len(trimmed) > 200:
            trimmed = trimmed[:200] + "..."
        return f"요약: {trimmed}"

    def _infer_openai(self, text: str) -> str:
        if not settings.openai_api_key:
            raise ModelConfigError("OPENAI_API_KEY is required when LLM_PROVIDER=openai")

        try:
            client = OpenAI(
                api_key=settings.openai_api_key,
                base_url=settings.openai_base_url,
                timeout=self.timeout_s,
            )
            completion = client.chat.completions.create(
                model=settings.openai_model,
                messages=[
                    {"role": "system", "content": "You are a concise assistant. Summarize user text."},
                    {"role": "user", "content": text},
                ],
                temperature=0.2,
            )
            content = (completion.choices[0].message.content or "").strip()
            if not content:
                raise ModelInferenceError("empty response from OpenAI")
            return content
        except ModelConfigError:
            raise
        except Exception as e:
            raise ModelInferenceError(f"openai inference failed: {e}") from e

    def _infer_ollama(self, text: str) -> str:
        url = f"{settings.ollama_base_url.rstrip('/')}/api/generate"
        payload = {
            "model": settings.ollama_model,
            "prompt": text,
            "stream": False,
        }

        try:
            with httpx.Client(timeout=self.timeout_s) as client:
                response = client.post(url, json=payload)
                response.raise_for_status()
                data = response.json()

            content = (data.get("response") or "").strip()
            if not content:
                raise ModelInferenceError("empty response from Ollama")
            return content
        except ModelInferenceError:
            raise
        except Exception as e:
            raise ModelInferenceError(f"ollama inference failed: {e}") from e
