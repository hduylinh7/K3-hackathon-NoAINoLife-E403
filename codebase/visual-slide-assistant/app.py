"""Streamlit entry point for the VLearn Visual Slide Assistant prototype."""

from __future__ import annotations

from pathlib import Path

import streamlit as st

from models.response_schema import SlideAnalysisResponse
from services.llm_client import (
    CorrectionRequest,
    LLMClient,
    LLMClientError,
    SlideRequest,
)
from services.pdf_service import (
    PDFInfo,
    PDFServiceError,
    PageAssets,
    get_page_assets,
    get_pdf_info,
    hash_document,
)
from utils.page_resolver import PageResolutionError, resolve_target_page

APP_ROOT = Path(__file__).resolve().parent
DEMO_PDF_PATH = APP_ROOT / "sample_data" / "demo_slides.pdf"

QUICK_QUESTIONS = (
    "Tóm tắt trang này",
    "Giải thích nội dung trực quan",
    "Tìm insight chính",
)


@st.cache_data(show_spinner=False)
def cached_pdf_info(pdf_bytes: bytes) -> PDFInfo:
    """Cache validation and page counting by the uploaded file bytes."""

    return get_pdf_info(pdf_bytes)


@st.cache_data(show_spinner=False)
def cached_page_assets(pdf_bytes: bytes, page_number: int) -> PageAssets:
    """Cache only the image and text for each page the user visits."""

    return get_page_assets(pdf_bytes, page_number)


def demo_document_hash() -> str | None:
    """Identify the current generated synthetic deck as export-safe data."""

    if not DEMO_PDF_PATH.exists():
        return None
    return hash_document(DEMO_PDF_PATH.read_bytes())


def set_current_page(page_number: int, total_pages: int) -> None:
    """Keep the required current-page state and selector synchronized."""

    clamped = max(1, min(page_number, total_pages))
    st.session_state.current_page = clamped
    st.session_state.page_selector = clamped


def move_page(delta: int, total_pages: int) -> None:
    set_current_page(st.session_state.current_page + delta, total_pages)


def select_page(total_pages: int) -> None:
    set_current_page(int(st.session_state.page_selector), total_pages)


def schedule_current_page(page_number: int, total_pages: int) -> None:
    """Schedule selector synchronization before the next widget instantiation."""

    clamped = max(1, min(page_number, total_pages))
    st.session_state.current_page = clamped
    st.session_state.pending_page_selector = clamped


def render_structured_response(response: SlideAnalysisResponse) -> None:
    """Render product sections instead of exposing raw JSON."""

    st.markdown("#### Thông điệp chính")
    st.write(response.main_message)

    if response.visual_insights:
        st.markdown("#### Insight trực quan")
        for index, insight in enumerate(response.visual_insights, start=1):
            with st.container(border=True):
                st.markdown(f"**Insight {index}**")
                st.write(f"**Quan sát:** {insight.observation}")
                st.write(f"**Ý nghĩa:** {insight.interpretation}")
                st.caption(f"Căn cứ: {insight.evidence_location}")

    st.markdown("#### Giải thích")
    st.write(response.explanation)

    st.markdown("#### Căn cứ trên slide")
    if response.evidence:
        for evidence in response.evidence:
            st.markdown(f"- {evidence}")
    else:
        st.caption("Không có căn cứ trực tiếp được liệt kê.")

    if response.confidence == "high":
        st.caption("Độ tin cậy: HIGH")
    elif response.confidence == "medium":
        st.warning("Độ tin cậy: MEDIUM — nên kiểm tra lại căn cứ trên slide.")
    else:
        st.error("Độ tin cậy: LOW — không nên dùng như một kết luận chắc chắn.")

    if response.limitations:
        st.markdown("#### Giới hạn")
        for limitation in response.limitations:
            st.markdown(f"- {limitation}")

    if response.needs_more_context and response.suggested_next_action:
        st.info(f"**Bước tiếp theo:** {response.suggested_next_action}")


def classify_document(document_hash: str) -> str:
    known_demo_hash = demo_document_hash()
    return (
        "synthetic_demo"
        if known_demo_hash and document_hash == known_demo_hash
        else "user_upload"
    )


st.set_page_config(
    page_title="VLearn Visual Slide Assistant",
    page_icon="📊",
    layout="wide",
)

st.title("VLearn Visual Slide Assistant")
st.caption(
    "Prototype chỉ phân tích một trang PDF tại một thời điểm. "
    "AI không tự đoán trang đang xem."
)

llm_client = LLMClient.from_environment()
if llm_client.status.is_mock:
    st.warning(
        "MOCK MODE — kết quả chỉ kiểm thử UI và schema, không phải phân tích "
        f"AI thật. {llm_client.status.reason or ''}"
    )
else:
    st.success(
        f"REAL MODE — provider: {llm_client.status.provider}, "
        f"model: {llm_client.status.model}"
    )

with st.sidebar:
    st.header("Tài liệu")
    uploaded_file = st.file_uploader("Tải lên PDF", type=["pdf"])
    st.divider()
    st.subheader("Trạng thái AI")
    st.write(f"**Mode:** {llm_client.status.mode.upper()}")
    st.write(f"**Provider:** {llm_client.status.provider}")
    st.write(f"**Model:** {llm_client.status.model}")
    if llm_client.status.reason:
        st.caption(llm_client.status.reason)

if uploaded_file is None:
    st.info("Chưa có tài liệu. Hãy tải lên một file PDF từ thanh bên.")
    st.stop()

if not uploaded_file.name.lower().endswith(".pdf"):
    st.error("File đã chọn không có phần mở rộng .pdf.")
    st.stop()

pdf_bytes = uploaded_file.getvalue()

try:
    pdf_info = cached_pdf_info(pdf_bytes)
except PDFServiceError as exc:
    st.error(str(exc))
    st.stop()

if st.session_state.get("document_hash") != pdf_info.document_hash:
    st.session_state.document_hash = pdf_info.document_hash
    st.session_state.current_page = 1
    st.session_state.page_selector = 1
    st.session_state.chat_history = []

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

if "pending_page_selector" in st.session_state:
    st.session_state.page_selector = st.session_state.pop(
        "pending_page_selector"
    )

with st.sidebar:
    st.divider()
    st.write(f"**Tên tài liệu:** {uploaded_file.name}")
    st.write(f"**Tổng số trang:** {pdf_info.page_count}")
    st.write(f"**Trang hiện tại:** {st.session_state.current_page}")

    previous_column, next_column = st.columns(2)
    previous_column.button(
        "Trang trước",
        width="stretch",
        disabled=st.session_state.current_page <= 1,
        on_click=move_page,
        args=(-1, pdf_info.page_count),
    )
    next_column.button(
        "Trang sau",
        width="stretch",
        disabled=st.session_state.current_page >= pdf_info.page_count,
        on_click=move_page,
        args=(1, pdf_info.page_count),
    )

    st.number_input(
        "Chọn số trang",
        min_value=1,
        max_value=pdf_info.page_count,
        step=1,
        key="page_selector",
        on_change=select_page,
        args=(pdf_info.page_count,),
    )

try:
    page_assets = cached_page_assets(
        pdf_bytes,
        st.session_state.current_page,
    )
except PDFServiceError as exc:
    st.error(str(exc))
    st.stop()

slide_column, tutor_column = st.columns([1.25, 1], gap="large")

with slide_column:
    st.subheader(
        f"Đang xem trang {st.session_state.current_page} / {pdf_info.page_count}"
    )
    st.image(
        page_assets.image_bytes,
        width="stretch",
        caption=f"Trang {st.session_state.current_page} · "
        f"{page_assets.width} × {page_assets.height}px",
    )

with tutor_column:
    st.subheader("AI Tutor")
    st.caption(
        f"Context hiện tại: trang {st.session_state.current_page} / "
        f"{pdf_info.page_count}. Một câu hỏi có `trang N` sẽ ưu tiên trang N."
    )

    quick_columns = st.columns(3)
    pending_question: str | None = None
    for column, question in zip(quick_columns, QUICK_QUESTIONS, strict=True):
        if column.button(question, width="stretch"):
            pending_question = question

    st.divider()
    if not st.session_state.chat_history:
        st.info(
            "Hãy dùng một nút hỏi nhanh hoặc nhập câu hỏi về trang đang xem."
        )

    pending_correction: tuple[int, str] | None = None
    for history_index, item in enumerate(st.session_state.chat_history):
        with st.chat_message("user"):
            st.write(item["question"])
            st.caption(f"Context đã dùng: trang {item['page_number']}")
        with st.chat_message("assistant"):
            response = SlideAnalysisResponse.model_validate(item["response"])
            if item["mode"] == "mock":
                st.warning("Câu trả lời mock — không phải output AI thật.")
            render_structured_response(response)
            with st.expander("Sửa câu trả lời", expanded=False):
                correction_text = st.text_area(
                    "Chỉ rõ phần cần sửa",
                    placeholder=(
                        "Ví dụ: Bạn đọc nhầm. Đường màu xanh là mô hình A, "
                        "không phải mô hình B."
                    ),
                    key=f"correction_text_{history_index}",
                )
                if st.button(
                    "Gửi correction và phân tích lại",
                    key=f"submit_correction_{history_index}",
                    width="stretch",
                ):
                    pending_correction = (history_index, correction_text)

    if pending_correction is not None:
        history_index, correction_text = pending_correction
        source_item = st.session_state.chat_history[history_index]
        correction_text = correction_text.strip()
        if not correction_text:
            st.error("Nội dung sửa câu trả lời không được để trống.")
        else:
            try:
                target_page = int(source_item["page_number"])
                target_assets = cached_page_assets(pdf_bytes, target_page)
                original_question = source_item.get(
                    "original_question",
                    source_item["question"],
                )
                request = SlideRequest(
                    document_name=uploaded_file.name,
                    document_hash=pdf_info.document_hash,
                    page_number=target_page,
                    total_pages=pdf_info.page_count,
                    question=original_question,
                    extracted_text=target_assets.extracted_text,
                    page_image=target_assets.image_bytes,
                    data_classification=classify_document(pdf_info.document_hash),
                )
                correction = CorrectionRequest(
                    original_question=original_question,
                    previous_response=source_item["response"],
                    user_correction=correction_text,
                )
                with st.spinner(
                    f"Đang kiểm tra correction trên trang {target_page}..."
                ):
                    corrected_response = llm_client.analyze(
                        request,
                        correction=correction,
                    )

                st.session_state.chat_history.append(
                    {
                        "question": f"Sửa câu trả lời: {correction_text}",
                        "original_question": original_question,
                        "page_number": target_page,
                        "response": corrected_response.model_dump(mode="json"),
                        "mode": llm_client.status.mode,
                        "provider": llm_client.status.provider,
                        "model": llm_client.status.model,
                        "correction_of": history_index,
                    }
                )
                schedule_current_page(target_page, pdf_info.page_count)
                st.rerun()
            except (PDFServiceError, LLMClientError) as exc:
                st.error(str(exc))

    custom_question = st.chat_input(
        "Ví dụ: Biểu đồ bên phải cho thấy điều gì?"
    )
    submitted_question = pending_question or custom_question

    if submitted_question is not None:
        question = submitted_question.strip()
        if not question:
            st.error("Câu hỏi không được để trống.")
        else:
            try:
                target_page = resolve_target_page(
                    question,
                    current_page=st.session_state.current_page,
                    total_pages=pdf_info.page_count,
                )
                target_assets = cached_page_assets(pdf_bytes, target_page)
                request = SlideRequest(
                    document_name=uploaded_file.name,
                    document_hash=pdf_info.document_hash,
                    page_number=target_page,
                    total_pages=pdf_info.page_count,
                    question=question,
                    extracted_text=target_assets.extracted_text,
                    page_image=target_assets.image_bytes,
                    data_classification=classify_document(pdf_info.document_hash),
                )
                with st.spinner(f"Đang phân tích trang {target_page}..."):
                    response = llm_client.analyze(request)

                st.session_state.chat_history.append(
                    {
                        "question": question,
                        "page_number": target_page,
                        "response": response.model_dump(mode="json"),
                        "mode": llm_client.status.mode,
                        "provider": llm_client.status.provider,
                        "model": llm_client.status.model,
                    }
                )
                schedule_current_page(target_page, pdf_info.page_count)
                st.rerun()
            except (PageResolutionError, PDFServiceError, LLMClientError) as exc:
                st.error(str(exc))
