"""Tests for trace privacy controls."""

from __future__ import annotations

from pathlib import Path

from services.trace_service import TraceService


def test_trace_never_contains_api_key_or_raw_media(
    tmp_path: Path,
    monkeypatch,
) -> None:
    secret = "gemini-secret-value-123"
    monkeypatch.setenv("GEMINI_API_KEY", secret)
    trace_file = tmp_path / "trace.jsonl"
    service = TraceService(trace_file)

    service.record(
        provider="gemini",
        model="configured-in-env",
        mode="real",
        document_hash="abc123",
        page_number=2,
        question=f"Liên hệ test@example.com; token {secret}",
        latency_ms=12,
        response={
            "main_message": f"Never echo {secret}",
            "api_key": secret,
            "page_image": "BASE64_IMAGE_DATA",
            "extracted_text": "FULL PAGE TEXT",
        },
        schema_valid=False,
        error=None,
        data_classification="synthetic_demo",
    )

    raw_trace = trace_file.read_text(encoding="utf-8")
    assert secret not in raw_trace
    assert "BASE64_IMAGE_DATA" not in raw_trace
    assert "FULL PAGE TEXT" not in raw_trace
    assert "test@example.com" not in raw_trace
    assert "[REDACTED_SECRET]" in raw_trace


def test_user_upload_trace_redacts_question_response_and_error(
    tmp_path: Path,
) -> None:
    trace_file = tmp_path / "trace.jsonl"
    service = TraceService(trace_file)

    service.record(
        provider="gemini",
        model="configured-in-env",
        mode="real",
        document_hash="abc123",
        page_number=1,
        question="Tên riêng và mã học viên không nên được lưu",
        latency_ms=10,
        response={"main_message": "Nội dung tài liệu riêng tư"},
        schema_valid=False,
        error="Lỗi có thể chứa nội dung riêng tư",
        data_classification="user_upload",
    )

    raw_trace = trace_file.read_text(encoding="utf-8")
    assert "mã học viên" not in raw_trace
    assert "tài liệu riêng tư" not in raw_trace
    assert "Lỗi có thể chứa" not in raw_trace
    assert raw_trace.count("[REDACTED_USER_CONTENT]") == 2
    assert "[REDACTED_USER_ERROR]" in raw_trace
