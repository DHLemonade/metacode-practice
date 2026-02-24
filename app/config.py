import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    app_name: str = os.getenv("APP_NAME", "metacode-practice")
    max_input_chars: int = int(os.getenv("MAX_INPUT_CHARS", "2000"))
    infer_timeout_ms: int = int(os.getenv("INFER_TIMEOUT_MS", "8000"))
    log_level: str = os.getenv("LOG_LEVEL", "INFO")

    # 실습 기본은 mock, 실서비스 연결은 ollama
    llm_provider: str = os.getenv("LLM_PROVIDER", "ollama").lower()

    ollama_base_url: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    ollama_model: str = os.getenv("OLLAMA_MODEL", "llama3.2:3b")


settings = Settings()
