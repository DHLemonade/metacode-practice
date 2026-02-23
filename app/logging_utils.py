import json
import logging
import sys
from datetime import datetime, timezone
from typing import Any, Dict


def setup_logger(level: str) -> logging.Logger:
    logger = logging.getLogger("app")
    if logger.handlers:
        return logger

    logger.setLevel(level.upper())

    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(level.upper())
    formatter = logging.Formatter("%(message)s")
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
