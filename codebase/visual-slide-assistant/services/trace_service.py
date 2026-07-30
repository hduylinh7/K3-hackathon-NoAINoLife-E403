"""Privacy-aware local JSONL trace writer."""

from __future__ import annotations

import json
import os
import re
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_WRITE_LOCK = threading.Lock()
_CONTENT_EXPORTABLE_CLASSIFICATIONS = {"synthetic_demo", "commit_permitted"}

_SENSITIVE_KEYS = {
    "api_key",
    "apikey",
    "authorization",
    "page_image",
    "image_bytes",
    "base64",
    "pdf_bytes",
    "extracted_text",
    "full_pdf",
}

_EMAIL_PATTERN = re.compile(
    r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b",
    flags=re.IGNORECASE,
)
_PHONE_PATTERN = re.compile(r"(?<!\d)(?:\+?84|0)\s*(?:\d[\s.-]*){8,10}(?!\d)")


def _known_secrets() -> list[str]:
    return [
        value
        for name in ("GEMINI_API_KEY", "GOOGLE_API_KEY")
        if (value := os.getenv(name))
    ]


def _sanitize_string(value: str) -> str:
    sanitized = value
    for secret in _known_secrets():
        sanitized = sanitized.replace(secret, "[REDACTED_SECRET]")
    sanitized = _EMAIL_PATTERN.sub("[REDACTED_EMAIL]", sanitized)
    sanitized = _PHONE_PATTERN.sub("[REDACTED_PHONE]", sanitized)
    return sanitized


def sanitize_for_trace(value: Any, *, key: str | None = None) -> Any:
    """Recursively remove secrets, raw media, page text, and common PII."""

    if key and key.lower() in _SENSITIVE_KEYS:
        return "[REDACTED]"
    if isinstance(value, dict):
        return {
            str(item_key): sanitize_for_trace(item_value, key=str(item_key))
            for item_key, item_value in value.items()
        }
    if isinstance(value, (list, tuple)):
        return [sanitize_for_trace(item) for item in value]
    if isinstance(value, bytes):
        return "[REDACTED_BINARY]"
    if isinstance(value, str):
        return _sanitize_string(value)
    if value is None or isinstance(value, (bool, int, float)):
        return value
    return _sanitize_string(str(value))


class TraceService:
    """Append one sanitized JSON object per provider or mock invocation."""

    def __init__(self, trace_file: str | Path) -> None:
        self.trace_file = Path(trace_file)

    def record(
        self,
        *,
        provider: str,
        model: str,
        mode: str,
        document_hash: str,
        page_number: int,
        question: str,
        latency_ms: int,
        response: dict[str, Any] | str | None,
        schema_valid: bool,
        error: str | None,
        attempt: int = 1,
        data_classification: str = "user_upload",
    ) -> dict[str, Any]:
        may_store_content = (
            data_classification in _CONTENT_EXPORTABLE_CLASSIFICATIONS
        )
        record = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "provider": provider,
            "model": model,
            "mode": mode,
            "document_hash": document_hash,
            "page_number": page_number,
            "question": (
                question if may_store_content else "[REDACTED_USER_CONTENT]"
            ),
            "latency_ms": max(0, int(latency_ms)),
            "response": (
                response if may_store_content else "[REDACTED_USER_CONTENT]"
            ),
            "schema_valid": bool(schema_valid),
            "error": (
                error
                if may_store_content or error is None
                else "[REDACTED_USER_ERROR]"
            ),
            "attempt": attempt,
            "data_classification": data_classification,
        }
        sanitized = sanitize_for_trace(record)

        self.trace_file.parent.mkdir(parents=True, exist_ok=True)
        with _WRITE_LOCK:
            with self.trace_file.open("a", encoding="utf-8") as stream:
                stream.write(json.dumps(sanitized, ensure_ascii=False) + "\n")

        return sanitized
