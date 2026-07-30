"""Tests for structured provider output."""

from __future__ import annotations

import json

import pytest
from pydantic import ValidationError

from models.response_schema import (
    ResponseSchemaError,
    SlideAnalysisResponse,
    parse_slide_response,
)


def valid_payload() -> dict:
    return {
        "main_message": "Cả hai đường đều tăng.",
        "visual_insights": [
            {
                "observation": "Đường xanh đi lên từ trái sang phải.",
                "interpretation": "Chỉ số của series xanh tăng theo trục x.",
                "evidence_location": "Biểu đồ ở giữa trang",
            }
        ],
        "explanation": "Xu hướng tăng được nhìn thấy trực tiếp trên biểu đồ.",
        "evidence": ["Đường xanh trong biểu đồ"],
        "confidence": "high",
        "limitations": [],
        "needs_more_context": False,
        "suggested_next_action": None,
    }


def test_validate_response_schema() -> None:
    response = SlideAnalysisResponse.model_validate(valid_payload())
    assert response.confidence == "high"
    assert response.visual_insights[0].observation.startswith("Đường xanh")


def test_reject_invalid_confidence() -> None:
    payload = valid_payload()
    payload["confidence"] = "certain"
    with pytest.raises(ValidationError):
        SlideAnalysisResponse.model_validate(payload)


def test_low_confidence_requires_limitation() -> None:
    payload = valid_payload()
    payload["confidence"] = "low"
    with pytest.raises(ValidationError):
        SlideAnalysisResponse.model_validate(payload)


def test_more_context_requires_next_action() -> None:
    payload = valid_payload()
    payload["confidence"] = "low"
    payload["limitations"] = ["Thiếu legend"]
    payload["needs_more_context"] = True
    with pytest.raises(ValidationError):
        SlideAnalysisResponse.model_validate(payload)


def test_response_requires_evidence_or_limitation() -> None:
    payload = valid_payload()
    payload["evidence"] = []
    with pytest.raises(ValidationError):
        SlideAnalysisResponse.model_validate(payload)


def test_reject_blank_evidence_item() -> None:
    payload = valid_payload()
    payload["evidence"] = ["   "]
    with pytest.raises(ValidationError):
        SlideAnalysisResponse.model_validate(payload)


def test_high_confidence_cannot_need_more_context() -> None:
    payload = valid_payload()
    payload["limitations"] = ["Cần thêm trang liên quan"]
    payload["needs_more_context"] = True
    payload["suggested_next_action"] = "Mở trang liên quan"
    with pytest.raises(ValidationError):
        SlideAnalysisResponse.model_validate(payload)


def test_parse_markdown_fenced_json() -> None:
    raw = f"```json\n{json.dumps(valid_payload(), ensure_ascii=False)}\n```"
    response = parse_slide_response(raw)
    assert response.main_message == valid_payload()["main_message"]


def test_invalid_json_fails_cleanly() -> None:
    with pytest.raises(ResponseSchemaError):
        parse_slide_response("không phải JSON")
