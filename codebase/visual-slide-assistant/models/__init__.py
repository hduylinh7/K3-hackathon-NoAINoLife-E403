"""Validated data models used by the prototype."""

from .response_schema import (
    Confidence,
    ResponseSchemaError,
    SlideAnalysisResponse,
    VisualInsight,
    parse_slide_response,
)

__all__ = [
    "Confidence",
    "ResponseSchemaError",
    "SlideAnalysisResponse",
    "VisualInsight",
    "parse_slide_response",
]
