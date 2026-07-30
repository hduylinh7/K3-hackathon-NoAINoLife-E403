"""Unit tests for page-scoped PDF processing."""

from __future__ import annotations

from io import BytesIO

import pytest
from PIL import Image

from services.pdf_service import (
    InvalidPDFError,
    PageOutOfRangeError,
    count_pages,
    extract_page_text,
    get_page_assets,
    render_page,
)


def test_count_pages(three_page_pdf: bytes) -> None:
    assert count_pages(three_page_pdf) == 3


def test_first_and_last_page_text(three_page_pdf: bytes) -> None:
    assert "FIRST PAGE" in extract_page_text(three_page_pdf, 1)
    assert "LAST PAGE" in extract_page_text(three_page_pdf, 3)


def test_render_correct_page_as_png(three_page_pdf: bytes) -> None:
    first_png = render_page(three_page_pdf, 1, dpi=96)
    last_png = render_page(three_page_pdf, 3, dpi=96)

    assert first_png.startswith(b"\x89PNG")
    assert last_png.startswith(b"\x89PNG")
    assert first_png != last_png

    first_image = Image.open(BytesIO(first_png)).convert("RGB")
    last_image = Image.open(BytesIO(last_png)).convert("RGB")
    first_pixel = first_image.getpixel((10, 10))
    last_pixel = last_image.getpixel((10, 10))
    assert first_pixel[0] > first_pixel[2]
    assert last_pixel[2] > last_pixel[0]


def test_page_assets_contain_only_requested_page(three_page_pdf: bytes) -> None:
    assets = get_page_assets(three_page_pdf, 2, dpi=96)
    assert assets.page_number == 2
    assert "MIDDLE PAGE" in assets.extracted_text
    assert "FIRST PAGE" not in assets.extracted_text
    assert "LAST PAGE" not in assets.extracted_text


@pytest.mark.parametrize("page_number", [0, 4])
def test_page_out_of_range(three_page_pdf: bytes, page_number: int) -> None:
    with pytest.raises(PageOutOfRangeError):
        get_page_assets(three_page_pdf, page_number)


def test_corrupt_pdf_is_rejected() -> None:
    with pytest.raises(InvalidPDFError):
        count_pages(b"this is not a PDF")
