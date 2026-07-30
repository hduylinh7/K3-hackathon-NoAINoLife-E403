"""Structured response schema for slide analysis."""

from __future__ import annotations

import json
import re
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    ValidationError,
    model_validator,
)

Confidence = Literal["high", "medium", "low"]
EvidenceItem = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=2_000),
]
LimitationItem = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=2_000),
]


class ResponseSchemaError(ValueError):
    """The provider response cannot be validated against the product schema."""


class VisualInsight(BaseModel):
    """One grounded observation and its explicitly separated interpretation."""

    model_config = ConfigDict(extra="forbid")

    observation: str = Field(min_length=1, max_length=2_000)
    interpretation: str = Field(min_length=1, max_length=2_000)
    evidence_location: str = Field(min_length=1, max_length=1_000)


class SlideAnalysisResponse(BaseModel):
    """Response shape rendered by the Tutor UI."""

    model_config = ConfigDict(extra="forbid")

    main_message: str = Field(min_length=1, max_length=3_000)
    visual_insights: list[VisualInsight] = Field(max_length=12)
    explanation: str = Field(min_length=1, max_length=6_000)
    evidence: list[EvidenceItem] = Field(max_length=20)
    confidence: Confidence
    limitations: list[LimitationItem] = Field(max_length=20)
    needs_more_context: bool
    suggested_next_action: str | None

    @model_validator(mode="after")
    def validate_uncertainty_contract(self) -> "SlideAnalysisResponse":
        if not self.evidence and not self.limitations:
            raise ValueError(
                "Câu trả lời phải có evidence hoặc nêu rõ limitation khi chưa đủ evidence"
            )

        if self.confidence == "low" and not self.limitations:
            raise ValueError("confidence='low' phải đi kèm ít nhất một limitation")

        if self.needs_more_context:
            if self.confidence == "high":
                raise ValueError(
                    "needs_more_context=true không thể đi cùng confidence='high'"
                )
            if not self.limitations:
                raise ValueError(
                    "needs_more_context=true phải nêu rõ ít nhất một limitation"
                )
            if not self.suggested_next_action or not self.suggested_next_action.strip():
                raise ValueError(
                    "needs_more_context=true phải có suggested_next_action"
                )

        return self


_FENCED_JSON_PATTERN = re.compile(
    r"^\s*```(?:json)?\s*(.*?)\s*```\s*$",
    flags=re.IGNORECASE | re.DOTALL,
)


def _remove_markdown_fence(raw_text: str) -> str:
    match = _FENCED_JSON_PATTERN.match(raw_text)
    return match.group(1).strip() if match else raw_text.strip()


def parse_slide_response(raw_text: str) -> SlideAnalysisResponse:
    """Parse JSON, tolerating only common wrapper text such as markdown fences."""

    if not raw_text or not raw_text.strip():
        raise ResponseSchemaError("Mô hình không trả về nội dung.")

    cleaned = _remove_markdown_fence(raw_text)
    try:
        payload = json.loads(cleaned)
    except json.JSONDecodeError:
        # Some providers prepend a short sentence despite JSON mode. Recover a
        # single complete object, but never guess or synthesize missing fields.
        first_brace = cleaned.find("{")
        last_brace = cleaned.rfind("}")
        if first_brace < 0 or last_brace <= first_brace:
            raise ResponseSchemaError("Câu trả lời không chứa JSON hợp lệ.")
        try:
            payload = json.loads(cleaned[first_brace : last_brace + 1])
        except json.JSONDecodeError as exc:
            raise ResponseSchemaError("Không thể parse JSON từ mô hình.") from exc

    try:
        return SlideAnalysisResponse.model_validate(payload)
    except ValidationError as exc:
        raise ResponseSchemaError(
            "JSON từ mô hình không đúng schema câu trả lời."
        ) from exc
