"""Tests that the default client remains offline and explicitly mocked."""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest

from models.response_schema import SlideAnalysisResponse
from services.llm_client import (
    CorrectionRequest,
    LLMImageTooLargeError,
    LLMClient,
    LLMRateLimitError,
    LLMResponseError,
    SlideRequest,
    _classify_provider_error,
)
from services.trace_service import TraceService


def make_request() -> SlideRequest:
    return SlideRequest(
        document_name="demo.pdf",
        document_hash="synthetic-hash",
        page_number=2,
        total_pages=6,
        question="Xu hướng chính là gì?",
        extracted_text="Model A Model B",
        page_image=b"\x89PNG\r\nmock-only",
        data_classification="synthetic_demo",
    )


def test_missing_configuration_uses_explicit_mock(tmp_path: Path) -> None:
    client = LLMClient(
        api_key=None,
        model=None,
        force_mock=False,
        trace_service=TraceService(tmp_path / "trace.jsonl"),
    )
    response = client.analyze(make_request())

    assert client.status.is_mock
    assert response.confidence == "low"
    assert "MOCK MODE" in response.main_message
    assert response.limitations


def test_mock_correction_flow_is_labelled(tmp_path: Path) -> None:
    client = LLMClient(
        api_key="unused",
        model="unused",
        force_mock=True,
        trace_service=TraceService(tmp_path / "trace.jsonl"),
    )
    previous = client.analyze(make_request())
    corrected = client.analyze(
        make_request(),
        correction=CorrectionRequest(
            original_question=make_request().question,
            previous_response=previous,
            user_correction="Đường xanh là Model A.",
        ),
    )

    assert "MOCK MODE" in corrected.main_message
    assert "correction" in corrected.main_message.lower()


def test_image_too_large_is_rejected_before_provider_call(tmp_path: Path) -> None:
    client = LLMClient(
        api_key=None,
        model=None,
        force_mock=False,
        trace_service=TraceService(tmp_path / "trace.jsonl"),
    )
    oversized = replace(
        make_request(),
        page_image=b"x" * (8 * 1024 * 1024 + 1),
    )
    with pytest.raises(LLMImageTooLargeError):
        client.analyze(oversized)


def test_schema_error_retries_exactly_once(
    tmp_path: Path,
    monkeypatch,
) -> None:
    client = LLMClient(
        api_key="test-key",
        model="test-model",
        force_mock=False,
        trace_service=TraceService(tmp_path / "trace.jsonl"),
    )
    valid_response = {
        "main_message": "Có căn cứ.",
        "visual_insights": [],
        "explanation": "Câu trả lời hợp lệ sau retry.",
        "evidence": ["Biểu đồ giữa trang"],
        "confidence": "medium",
        "limitations": [],
        "needs_more_context": False,
        "suggested_next_action": None,
    }
    provider_outputs = iter(["not-json", json.dumps(valid_response)])
    call_count = 0

    def fake_call(_image: bytes, _prompt: str) -> str:
        nonlocal call_count
        call_count += 1
        return next(provider_outputs)

    monkeypatch.setattr(client, "_call_gemini", fake_call)
    response = client.analyze(make_request())

    assert call_count == 2
    assert response.main_message == "Có căn cứ."
    trace_lines = (tmp_path / "trace.jsonl").read_text(
        encoding="utf-8"
    ).splitlines()
    assert len(trace_lines) == 2


def test_invalid_schema_after_retry_fails_cleanly(
    tmp_path: Path,
    monkeypatch,
) -> None:
    client = LLMClient(
        api_key="test-key",
        model="test-model",
        force_mock=False,
        trace_service=TraceService(tmp_path / "trace.jsonl"),
    )
    call_count = 0

    def always_invalid(_image: bytes, _prompt: str) -> str:
        nonlocal call_count
        call_count += 1
        return "still-not-json"

    monkeypatch.setattr(client, "_call_gemini", always_invalid)

    with pytest.raises(LLMResponseError):
        client.analyze(make_request())
    assert call_count == 2


def test_rate_limit_error_is_mapped_to_friendly_type() -> None:
    class FakeRateLimitError(Exception):
        code = 429

    mapped = _classify_provider_error(FakeRateLimitError("quota exhausted"))
    assert isinstance(mapped, LLMRateLimitError)


def test_provider_uses_standard_json_schema_channel(
    tmp_path: Path,
    monkeypatch,
) -> None:
    captured: dict = {}
    closed = False

    class FakeModels:
        def generate_content(self, **kwargs):
            captured.update(kwargs)
            return SimpleNamespace(text="{}")

    class FakeClient:
        models = FakeModels()

        def close(self) -> None:
            nonlocal closed
            closed = True

    monkeypatch.setattr(
        "services.llm_client.genai.Client",
        lambda **_kwargs: FakeClient(),
    )
    client = LLMClient(
        api_key="test-key",
        model="gemini-test-model",
        force_mock=False,
        trace_service=TraceService(tmp_path / "trace.jsonl"),
    )

    assert client._call_gemini(b"png-bytes", "user prompt") == "{}"

    config = captured["config"]
    assert config.response_schema is None
    assert (
        config.response_json_schema
        == SlideAnalysisResponse.model_json_schema()
    )
    assert closed
