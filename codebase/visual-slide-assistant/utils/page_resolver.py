"""Resolve the target 1-based page from a Vietnamese question."""

from __future__ import annotations

import re

PAGE_PATTERN = re.compile(
    r"\btrang(?:\s+(?:số|thứ))?\s*[:#-]?\s*(\d+)\b",
    flags=re.IGNORECASE,
)


class PageResolutionError(ValueError):
    """Base error safe to show to the user."""


class RequestedPageOutOfRangeError(PageResolutionError):
    """An explicit page reference is outside the PDF."""


class MultiplePagesRequestedError(PageResolutionError):
    """The single-page prototype received multiple target pages."""


def resolve_target_page(
    question: str,
    current_page: int,
    total_pages: int,
) -> int:
    """Resolve a single target page deterministically.

    An explicit ``trang N`` reference wins over ``current_page``. If no page
    number is present (including the phrase ``trang này``), the current page is
    used. Multiple distinct explicit pages are rejected because the MVP only
    analyzes one page at a time.
    """

    if total_pages < 1:
        raise PageResolutionError("Tài liệu không có trang hợp lệ.")
    if current_page < 1 or current_page > total_pages:
        raise RequestedPageOutOfRangeError(
            f"Trang hiện tại {current_page} nằm ngoài phạm vi 1-{total_pages}."
        )

    matches = [int(value) for value in PAGE_PATTERN.findall(question or "")]
    distinct_pages = list(dict.fromkeys(matches))

    if len(distinct_pages) > 1:
        pages = ", ".join(str(page) for page in distinct_pages)
        raise MultiplePagesRequestedError(
            "Prototype chỉ phân tích một trang mỗi lần. "
            f"Hãy chọn một trong các trang: {pages}."
        )

    target_page = distinct_pages[0] if distinct_pages else current_page
    if target_page < 1 or target_page > total_pages:
        raise RequestedPageOutOfRangeError(
            f"Trang {target_page} nằm ngoài phạm vi 1-{total_pages}."
        )

    return target_page
