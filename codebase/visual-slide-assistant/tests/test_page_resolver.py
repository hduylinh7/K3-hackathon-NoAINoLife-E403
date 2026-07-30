"""Tests for deterministic target-page resolution."""

from __future__ import annotations

import pytest

from utils.page_resolver import (
    MultiplePagesRequestedError,
    RequestedPageOutOfRangeError,
    resolve_target_page,
)


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        ("Tóm tắt trang 4", 4),
        ("Giải thích Trang số 4 giúp mình", 4),
        ("Insight ở trang thứ 4 là gì?", 4),
    ],
)
def test_explicit_page_wins(
    question: str,
    expected: int,
) -> None:
    assert resolve_target_page(question, current_page=2, total_pages=6) == expected


def test_this_page_uses_current_page() -> None:
    assert (
        resolve_target_page(
            "Tóm tắt trang này",
            current_page=3,
            total_pages=6,
        )
        == 3
    )


def test_question_without_page_uses_current_page() -> None:
    assert (
        resolve_target_page(
            "Biểu đồ bên phải cho thấy điều gì?",
            current_page=5,
            total_pages=6,
        )
        == 5
    )


@pytest.mark.parametrize("question", ["Tóm tắt trang 0", "Mở trang 7"])
def test_explicit_page_out_of_range(question: str) -> None:
    with pytest.raises(RequestedPageOutOfRangeError):
        resolve_target_page(question, current_page=2, total_pages=6)


def test_multiple_pages_are_rejected() -> None:
    with pytest.raises(MultiplePagesRequestedError):
        resolve_target_page(
            "So sánh trang 2 và trang 4",
            current_page=2,
            total_pages=6,
        )
