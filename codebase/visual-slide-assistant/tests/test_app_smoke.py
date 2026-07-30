"""Smoke-test the Streamlit upload, navigation, and mock Tutor flow."""

from __future__ import annotations

from pathlib import Path

from streamlit.testing.v1 import AppTest


def test_app_upload_navigation_and_mock_question(monkeypatch) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    monkeypatch.setenv("USE_MOCK_LLM", "true")
    app_root = Path(__file__).resolve().parents[1]
    app_path = app_root / "app.py"
    pdf_bytes = (app_root / "sample_data" / "demo_slides.pdf").read_bytes()

    app = AppTest.from_file(str(app_path), default_timeout=30).run()
    assert not app.exception
    assert app.title[0].value == "VLearn Visual Slide Assistant"

    app.file_uploader[0].upload(
        "demo_slides.pdf",
        pdf_bytes,
        "application/pdf",
    ).run(timeout=30)
    assert not app.exception
    assert any(
        element.value == "Đang xem trang 1 / 6"
        for element in app.subheader
    )

    next_button = next(
        button for button in app.button if button.label == "Trang sau"
    )
    next_button.click().run(timeout=30)
    assert not app.exception
    assert any(
        element.value == "Đang xem trang 2 / 6"
        for element in app.subheader
    )

    quick_question = next(
        button for button in app.button if button.label == "Tóm tắt trang này"
    )
    quick_question.click().run(timeout=30)
    assert not app.exception
    history = app.session_state["chat_history"]
    assert len(history) == 1
    assert history[0]["page_number"] == 2
    assert history[0]["mode"] == "mock"
    assert "MOCK MODE" in history[0]["response"]["main_message"]

    app.chat_input[0].set_value("Tóm tắt trang 4").run(timeout=30)
    assert not app.exception
    history = app.session_state["chat_history"]
    assert len(history) == 2
    assert history[-1]["page_number"] == 4
    assert any(
        element.value == "Đang xem trang 4 / 6"
        for element in app.subheader
    )

    app.text_area[0].set_value(
        "Bạn đọc nhầm. Đường màu xanh là Model A."
    ).run(timeout=30)
    correction_button = next(
        button
        for button in app.button
        if button.label == "Gửi correction và phân tích lại"
    )
    correction_button.click().run(timeout=30)
    assert not app.exception
    history = app.session_state["chat_history"]
    assert len(history) == 3
    assert history[-1]["correction_of"] == 0
    assert history[-1]["page_number"] == 2
    assert "correction" in history[-1]["response"]["main_message"].lower()
