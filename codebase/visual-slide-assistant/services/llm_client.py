"""Gemini multimodal adapter and explicit mock implementation.

This is the only module that imports and calls the Google Gen AI SDK.
"""

from __future__ import annotations

import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from dotenv import load_dotenv
from google import genai
from google.genai import types

from models.response_schema import (
    ResponseSchemaError,
    SlideAnalysisResponse,
    parse_slide_response,
)
from services.prompt_builder import (
    CorrectionPromptContext,
    SYSTEM_PROMPT,
    build_retry_prompt,
    build_user_prompt,
)
from services.trace_service import TraceService

APP_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_TRACE_FILE = APP_ROOT / "logs" / "ai_trace.jsonl"
MAX_INPUT_IMAGE_BYTES = 8 * 1024 * 1024


class LLMClientError(Exception):
    """Base provider error whose message is safe for the UI."""


class LLMConfigurationError(LLMClientError):
    """Real mode is missing a required environment variable."""


class EmptyQuestionError(LLMClientError):
    """The user submitted a blank question."""


class LLMTimeoutError(LLMClientError):
    """The provider call timed out."""


class LLMRateLimitError(LLMClientError):
    """The provider rejected the request because of rate limits."""


class LLMRefusalError(LLMClientError):
    """The provider returned no usable content."""


class LLMResponseError(LLMClientError):
    """The provider returned invalid structured output after one retry."""


class LLMProviderError(LLMClientError):
    """A provider error not covered by a more specific category."""


class LLMImageTooLargeError(LLMClientError):
    """The rendered page exceeds the client-side payload limit."""


@dataclass(frozen=True)
class SlideRequest:
    """Logical payload for one page-scoped multimodal call."""

    document_name: str
    document_hash: str
    page_number: int
    total_pages: int
    question: str
    extracted_text: str
    page_image: bytes
    data_classification: str = "user_upload"


@dataclass(frozen=True)
class CorrectionRequest:
    """Prior interaction context required by the correction flow."""

    original_question: str
    previous_response: SlideAnalysisResponse | dict[str, Any]
    user_correction: str


@dataclass(frozen=True)
class RuntimeStatus:
    """What the UI must disclose before a user invokes the Tutor."""

    mode: Literal["real", "mock"]
    provider: str
    model: str
    reason: str | None = None

    @property
    def is_mock(self) -> bool:
        return self.mode == "mock"


def _parse_env_flag(value: str | None) -> bool:
    return (value or "").strip().lower() in {"1", "true", "yes", "on"}


def _classify_provider_error(exc: Exception) -> LLMClientError:
    if isinstance(exc, LLMClientError):
        return exc

    code = getattr(exc, "code", None) or getattr(exc, "status_code", None)
    message = str(exc).lower()

    if code == 429 or "429" in message or "rate limit" in message:
        return LLMRateLimitError(
            "Gemini đang giới hạn tần suất gọi. Hãy chờ một chút rồi thử lại."
        )
    if isinstance(exc, TimeoutError) or "timeout" in message or "timed out" in message:
        return LLMTimeoutError(
            "Lời gọi Gemini đã quá thời gian chờ. Hãy thử lại."
        )
    if (
        "blocked" in message
        or "safety" in message
        or "finish_reason" in message
    ):
        return LLMRefusalError(
            "Mô hình đã từ chối xử lý trang hoặc câu hỏi này."
        )
    return LLMProviderError(
        "Không thể hoàn tất lời gọi Gemini. Chi tiết kỹ thuật đã được ghi local."
    )


class LLMClient:
    """One adapter exposing either real Gemini or an explicit deterministic mock."""

    def __init__(
        self,
        *,
        api_key: str | None,
        model: str | None,
        force_mock: bool,
        trace_service: TraceService,
    ) -> None:
        self._api_key = (api_key or "").strip()
        self._configured_model = (model or "").strip()
        self.trace_service = trace_service

        missing: list[str] = []
        if not self._api_key:
            missing.append("GEMINI_API_KEY")
        if not self._configured_model:
            missing.append("GEMINI_MODEL")

        if force_mock:
            self.status = RuntimeStatus(
                mode="mock",
                provider="mock",
                model="mock-structured-response-v1",
                reason="USE_MOCK_LLM=true",
            )
        elif missing:
            self.status = RuntimeStatus(
                mode="mock",
                provider="mock",
                model="mock-structured-response-v1",
                reason=f"Thiếu cấu hình: {', '.join(missing)}",
            )
        else:
            self.status = RuntimeStatus(
                mode="real",
                provider="gemini",
                model=self._configured_model,
            )

    @classmethod
    def from_environment(
        cls,
        *,
        trace_file: str | Path = DEFAULT_TRACE_FILE,
    ) -> "LLMClient":
        load_dotenv(APP_ROOT / ".env")
        return cls(
            api_key=os.getenv("GEMINI_API_KEY"),
            model=os.getenv("GEMINI_MODEL"),
            force_mock=_parse_env_flag(os.getenv("USE_MOCK_LLM")),
            trace_service=TraceService(trace_file),
        )

    def analyze(
        self,
        request: SlideRequest,
        *,
        correction: CorrectionRequest | None = None,
    ) -> SlideAnalysisResponse:
        self._validate_request(request, correction)

        prompt_correction = None
        if correction is not None:
            previous = correction.previous_response
            if isinstance(previous, SlideAnalysisResponse):
                previous = previous.model_dump(mode="json")
            prompt_correction = CorrectionPromptContext(
                original_question=correction.original_question,
                previous_response=previous,
                user_correction=correction.user_correction,
            )

        user_prompt = build_user_prompt(
            document_name=request.document_name,
            page_number=request.page_number,
            total_pages=request.total_pages,
            question=request.question,
            extracted_text=request.extracted_text,
            correction=prompt_correction,
        )

        if self.status.is_mock:
            return self._mock_analysis(request, correction)
        return self._real_analysis(request, user_prompt)

    @staticmethod
    def _validate_request(
        request: SlideRequest,
        correction: CorrectionRequest | None,
    ) -> None:
        if not request.question or not request.question.strip():
            raise EmptyQuestionError("Câu hỏi không được để trống.")
        if request.page_number < 1 or request.page_number > request.total_pages:
            raise LLMClientError(
                f"Trang {request.page_number} nằm ngoài phạm vi "
                f"1-{request.total_pages}."
            )
        if not request.page_image:
            raise LLMClientError("Không có ảnh trang để gửi tới mô hình.")
        if len(request.page_image) > MAX_INPUT_IMAGE_BYTES:
            raise LLMImageTooLargeError(
                "Ảnh trang quá lớn để gửi tới Gemini. Hãy dùng PDF có trang nhỏ hơn."
            )
        if correction is not None and not correction.user_correction.strip():
            raise EmptyQuestionError("Nội dung sửa câu trả lời không được để trống.")

    def _mock_analysis(
        self,
        request: SlideRequest,
        correction: CorrectionRequest | None,
    ) -> SlideAnalysisResponse:
        started = time.perf_counter()
        if correction is None:
            main_message = (
                f"MOCK MODE: đã nhận yêu cầu cho trang {request.page_number}, "
                "nhưng không có phân tích AI thật."
            )
            explanation = (
                "Luồng mock chỉ xác nhận ứng dụng đã chọn đúng trang, tạo ảnh "
                "và text, rồi render đúng schema. Nội dung này không phải kết "
                "luận về slide."
            )
        else:
            main_message = (
                "MOCK MODE: đã nhận correction và giữ đúng context của câu hỏi gốc."
            )
            explanation = (
                "Luồng sửa đã nhận ảnh trang, câu hỏi gốc, câu trả lời trước "
                "và phản hồi của người dùng. Không có mô hình thật phân tích lại."
            )

        response = SlideAnalysisResponse(
            main_message=main_message,
            visual_insights=[],
            explanation=explanation,
            evidence=[],
            confidence="low",
            limitations=[
                "Mock client không đọc nội dung trực quan và không tạo insight thật."
            ],
            needs_more_context=True,
            suggested_next_action=(
                "Cấu hình GEMINI_API_KEY và GEMINI_MODEL, sau đó đặt "
                "USE_MOCK_LLM=false để chạy real mode."
            ),
        )
        latency_ms = round((time.perf_counter() - started) * 1000)
        self.trace_service.record(
            provider=self.status.provider,
            model=self.status.model,
            mode=self.status.mode,
            document_hash=request.document_hash,
            page_number=request.page_number,
            question=request.question,
            latency_ms=latency_ms,
            response=response.model_dump(mode="json"),
            schema_valid=True,
            error=None,
            data_classification=request.data_classification,
        )
        return response

    def _real_analysis(
        self,
        request: SlideRequest,
        user_prompt: str,
    ) -> SlideAnalysisResponse:
        if not self._api_key or not self._configured_model:
            raise LLMConfigurationError(
                "Real mode cần cả GEMINI_API_KEY và GEMINI_MODEL."
            )

        prompt = user_prompt
        last_schema_error: ResponseSchemaError | None = None

        for attempt in (1, 2):
            started = time.perf_counter()
            raw_text: str | None = None
            try:
                raw_text = self._call_gemini(request.page_image, prompt)
                parsed = parse_slide_response(raw_text)
                latency_ms = round((time.perf_counter() - started) * 1000)
                self.trace_service.record(
                    provider=self.status.provider,
                    model=self.status.model,
                    mode=self.status.mode,
                    document_hash=request.document_hash,
                    page_number=request.page_number,
                    question=request.question,
                    latency_ms=latency_ms,
                    response=parsed.model_dump(mode="json"),
                    schema_valid=True,
                    error=None,
                    attempt=attempt,
                    data_classification=request.data_classification,
                )
                return parsed
            except ResponseSchemaError as exc:
                last_schema_error = exc
                latency_ms = round((time.perf_counter() - started) * 1000)
                self.trace_service.record(
                    provider=self.status.provider,
                    model=self.status.model,
                    mode=self.status.mode,
                    document_hash=request.document_hash,
                    page_number=request.page_number,
                    question=request.question,
                    latency_ms=latency_ms,
                    response={"raw_text": raw_text or ""},
                    schema_valid=False,
                    error=str(exc),
                    attempt=attempt,
                    data_classification=request.data_classification,
                )
                if attempt == 1:
                    prompt = build_retry_prompt(user_prompt)
                    continue
            except Exception as exc:
                latency_ms = round((time.perf_counter() - started) * 1000)
                friendly_error = _classify_provider_error(exc)
                self.trace_service.record(
                    provider=self.status.provider,
                    model=self.status.model,
                    mode=self.status.mode,
                    document_hash=request.document_hash,
                    page_number=request.page_number,
                    question=request.question,
                    latency_ms=latency_ms,
                    response={"raw_text": raw_text or ""},
                    schema_valid=False,
                    error=f"{type(exc).__name__}: {exc}",
                    attempt=attempt,
                    data_classification=request.data_classification,
                )
                raise friendly_error from exc

        raise LLMResponseError(
            "Gemini đã trả dữ liệu không đúng cấu trúc sau một lần thử lại. "
            "Hãy hỏi lại bằng câu ngắn hơn."
        ) from last_schema_error

    def _call_gemini(self, image_bytes: bytes, user_prompt: str) -> str:
        client = genai.Client(
            api_key=self._api_key,
            http_options=types.HttpOptions(timeout=60_000),
        )
        try:
            response = client.models.generate_content(
                model=self._configured_model,
                contents=[
                    user_prompt,
                    types.Part.from_bytes(
                        data=image_bytes,
                        mime_type="image/png",
                    ),
                ],
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_PROMPT,
                    response_mime_type="application/json",
                    # ``response_schema`` converts Pydantic's
                    # ``additionalProperties`` into a legacy protobuf field
                    # that Gemini 2.5 rejects. The JSON-schema channel keeps
                    # the standard keyword intact; the returned payload is
                    # still validated locally by ``parse_slide_response``.
                    response_json_schema=SlideAnalysisResponse.model_json_schema(),
                    temperature=0.1,
                    max_output_tokens=2_048,
                ),
            )
            try:
                raw_text = response.text
            except Exception as exc:
                raise LLMRefusalError(
                    "Mô hình không trả về nội dung có thể đọc được."
                ) from exc
            if not raw_text or not raw_text.strip():
                raise LLMRefusalError(
                    "Mô hình không trả về nội dung có thể đọc được."
                )
            return raw_text
        finally:
            close = getattr(client, "close", None)
            if callable(close):
                try:
                    close()
                except Exception:
                    # The provider result or original provider error is more
                    # important than a best-effort transport cleanup failure.
                    pass
