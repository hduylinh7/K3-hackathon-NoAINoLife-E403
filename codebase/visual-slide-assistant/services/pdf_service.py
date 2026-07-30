"""PDF reading, page rendering, and text extraction service.

All public page numbers are 1-based. PyMuPDF's 0-based indexing is kept inside
this module so the UI, prompts, traces, and tests use the same convention.
"""

from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
from math import sqrt

import fitz
from PIL import Image

DEFAULT_DPI = 150
DEFAULT_MAX_PIXELS = 12_000_000
DEFAULT_MAX_IMAGE_BYTES = 8 * 1024 * 1024


class PDFServiceError(Exception):
    """Base error whose message is safe to display in the UI."""


class InvalidPDFError(PDFServiceError):
    """The uploaded bytes are not a readable PDF."""


class EmptyPDFError(PDFServiceError):
    """The PDF has no pages."""


class EncryptedPDFError(PDFServiceError):
    """The PDF requires a password."""


class PageOutOfRangeError(PDFServiceError):
    """The requested 1-based page does not exist."""


class PageRenderError(PDFServiceError):
    """The requested page cannot be rendered."""


class ImageTooLargeError(PDFServiceError):
    """The rendered page is too large for the configured multimodal payload."""


@dataclass(frozen=True)
class PDFInfo:
    """Stable metadata needed by the UI."""

    page_count: int
    document_hash: str


@dataclass(frozen=True)
class PageAssets:
    """Image and text extracted from one and only one PDF page."""

    page_number: int
    image_bytes: bytes
    extracted_text: str
    width: int
    height: int


def hash_document(pdf_bytes: bytes) -> str:
    """Return a content hash without persisting the PDF."""

    return sha256(pdf_bytes).hexdigest()


def _open_pdf(pdf_bytes: bytes) -> fitz.Document:
    if not pdf_bytes:
        raise InvalidPDFError("File PDF đang trống.")

    try:
        document = fitz.open(stream=pdf_bytes, filetype="pdf")
    except Exception as exc:
        raise InvalidPDFError(
            "Không thể đọc file này như một PDF hợp lệ. "
            "Hãy kiểm tra file có bị lỗi hay không."
        ) from exc

    if document.needs_pass:
        document.close()
        raise EncryptedPDFError(
            "PDF đang được bảo vệ bằng mật khẩu và prototype chưa hỗ trợ mở khóa."
        )

    if not document.is_pdf:
        document.close()
        raise InvalidPDFError("File đã tải lên không phải là PDF hợp lệ.")

    if document.page_count < 1:
        document.close()
        raise EmptyPDFError("PDF không có trang nào để hiển thị.")

    return document


def get_pdf_info(pdf_bytes: bytes) -> PDFInfo:
    """Validate a PDF and return its page count and SHA-256 hash."""

    document = _open_pdf(pdf_bytes)
    try:
        return PDFInfo(
            page_count=document.page_count,
            document_hash=hash_document(pdf_bytes),
        )
    finally:
        document.close()


def count_pages(pdf_bytes: bytes) -> int:
    """Return the number of pages in a valid PDF."""

    return get_pdf_info(pdf_bytes).page_count


def _load_page(document: fitz.Document, page_number: int) -> fitz.Page:
    if page_number < 1 or page_number > document.page_count:
        raise PageOutOfRangeError(
            f"Trang {page_number} nằm ngoài phạm vi 1-{document.page_count}."
        )

    try:
        return document.load_page(page_number - 1)
    except Exception as exc:
        raise PageRenderError(
            f"Không thể mở trang {page_number}. Hãy thử một PDF khác."
        ) from exc


def _render_png(
    page: fitz.Page,
    *,
    dpi: int,
    max_pixels: int,
    max_image_bytes: int,
) -> tuple[bytes, int, int]:
    if dpi < 72:
        raise ValueError("dpi phải từ 72 trở lên")

    zoom = dpi / 72
    estimated_width = max(1, int(page.rect.width * zoom))
    estimated_height = max(1, int(page.rect.height * zoom))
    estimated_pixels = estimated_width * estimated_height

    if estimated_pixels > max_pixels:
        zoom *= sqrt(max_pixels / estimated_pixels)

    try:
        pixmap = page.get_pixmap(
            matrix=fitz.Matrix(zoom, zoom),
            alpha=False,
            colorspace=fitz.csRGB,
        )
        png_bytes = pixmap.tobytes("png")
    except Exception as exc:
        raise PageRenderError(
            f"Không thể render trang {page.number + 1} thành ảnh."
        ) from exc

    if len(png_bytes) > max_image_bytes:
        image = Image.open(BytesIO(png_bytes)).convert("RGB")
        optimized = BytesIO()
        image.save(optimized, format="PNG", optimize=True)
        png_bytes = optimized.getvalue()

    if len(png_bytes) > max_image_bytes:
        raise ImageTooLargeError(
            "Ảnh của trang này quá lớn để gửi an toàn tới mô hình. "
            "Hãy giảm kích thước trang hoặc chất lượng ảnh trong PDF."
        )

    return png_bytes, pixmap.width, pixmap.height


def get_page_assets(
    pdf_bytes: bytes,
    page_number: int,
    *,
    dpi: int = DEFAULT_DPI,
    max_pixels: int = DEFAULT_MAX_PIXELS,
    max_image_bytes: int = DEFAULT_MAX_IMAGE_BYTES,
) -> PageAssets:
    """Render and extract text from exactly one 1-based page."""

    document = _open_pdf(pdf_bytes)
    try:
        page = _load_page(document, page_number)
        try:
            extracted_text = page.get_text("text", sort=True).strip()
        except Exception:
            # Image-only pages are valid inputs. The multimodal image remains
            # the source of truth when no embedded text can be extracted.
            extracted_text = ""

        image_bytes, width, height = _render_png(
            page,
            dpi=dpi,
            max_pixels=max_pixels,
            max_image_bytes=max_image_bytes,
        )
        return PageAssets(
            page_number=page_number,
            image_bytes=image_bytes,
            extracted_text=extracted_text,
            width=width,
            height=height,
        )
    finally:
        document.close()


def render_page(pdf_bytes: bytes, page_number: int, *, dpi: int = DEFAULT_DPI) -> bytes:
    """Render one page to PNG bytes."""

    return get_page_assets(pdf_bytes, page_number, dpi=dpi).image_bytes


def extract_page_text(pdf_bytes: bytes, page_number: int) -> str:
    """Extract embedded text from one page without rendering other pages."""

    document = _open_pdf(pdf_bytes)
    try:
        page = _load_page(document, page_number)
        try:
            return page.get_text("text", sort=True).strip()
        except Exception as exc:
            raise PDFServiceError(
                f"Không thể trích xuất văn bản từ trang {page_number}."
            ) from exc
    finally:
        document.close()
