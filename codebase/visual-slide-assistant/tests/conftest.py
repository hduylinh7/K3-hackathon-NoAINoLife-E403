"""Shared synthetic PDF fixtures for unit tests."""

from __future__ import annotations

import fitz
import pytest


@pytest.fixture
def three_page_pdf() -> bytes:
    document = fitz.open()
    page_specs = (
        ("FIRST PAGE", (1.0, 0.85, 0.85)),
        ("MIDDLE PAGE", (0.85, 1.0, 0.85)),
        ("LAST PAGE", (0.85, 0.85, 1.0)),
    )
    for text, fill_color in page_specs:
        page = document.new_page(width=320, height=240)
        page.draw_rect(page.rect, color=fill_color, fill=fill_color)
        page.insert_text((72, 120), text, fontsize=20, color=(0, 0, 0))
    pdf_bytes = document.tobytes()
    document.close()
    return pdf_bytes
