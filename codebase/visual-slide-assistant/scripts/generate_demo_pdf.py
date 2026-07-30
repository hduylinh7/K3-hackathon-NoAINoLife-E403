"""Generate a deterministic six-page synthetic slide deck.

The generator reads ``demo_ground_truth.json`` so the chart values used for
drawing cannot silently drift from the eval-only source of truth.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from reportlab.lib import colors
from reportlab.pdfgen import canvas

APP_ROOT = Path(__file__).resolve().parents[1]
GROUND_TRUTH_PATH = APP_ROOT / "sample_data" / "demo_ground_truth.json"
OUTPUT_PATH = APP_ROOT / "sample_data" / "demo_slides.pdf"

PAGE_WIDTH = 960
PAGE_HEIGHT = 540

NAVY = colors.HexColor("#12263A")
BLUE = colors.HexColor("#2F6FED")
ORANGE = colors.HexColor("#F59E0B")
TEAL = colors.HexColor("#0F9D8A")
PURPLE = colors.HexColor("#7C3AED")
INK = colors.HexColor("#172033")
MUTED = colors.HexColor("#667085")
GRID = colors.HexColor("#D9E0EA")
PALE_BLUE = colors.HexColor("#EAF1FF")
PALE_ORANGE = colors.HexColor("#FFF4DB")
PALE_GREEN = colors.HexColor("#E7F8F4")
WHITE = colors.white


def _load_ground_truth() -> dict[str, Any]:
    with GROUND_TRUTH_PATH.open(encoding="utf-8") as stream:
        payload = json.load(stream)
    if payload.get("data_classification") != "synthetic_demo":
        raise ValueError("Ground truth must be explicitly classified as synthetic_demo")
    if len(payload.get("pages", [])) != 6:
        raise ValueError("Ground truth must define exactly six demo pages")
    return payload


def _page_data(ground_truth: dict[str, Any], page_number: int) -> dict[str, Any]:
    for page in ground_truth["pages"]:
        if page["page"] == page_number:
            return page
    raise KeyError(f"Missing ground truth for page {page_number}")


def _slide_frame(pdf: canvas.Canvas, page_number: int, title: str, kicker: str) -> None:
    pdf.setFillColor(WHITE)
    pdf.rect(0, 0, PAGE_WIDTH, PAGE_HEIGHT, fill=1, stroke=0)
    pdf.setFillColor(NAVY)
    pdf.rect(0, PAGE_HEIGHT - 14, PAGE_WIDTH, 14, fill=1, stroke=0)

    pdf.setFillColor(BLUE)
    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawString(56, PAGE_HEIGHT - 48, kicker.upper())

    pdf.setFillColor(INK)
    pdf.setFont("Helvetica-Bold", 28)
    pdf.drawString(56, PAGE_HEIGHT - 83, title)

    pdf.setStrokeColor(GRID)
    pdf.line(56, 34, PAGE_WIDTH - 56, 34)
    pdf.setFillColor(MUTED)
    pdf.setFont("Helvetica", 8)
    pdf.drawString(56, 19, "VLearn Visual Slide Assistant · synthetic demo data")
    pdf.drawRightString(PAGE_WIDTH - 56, 19, f"{page_number} / 6")


def _rounded_label(
    pdf: canvas.Canvas,
    x: float,
    y: float,
    width: float,
    text: str,
    fill_color: colors.Color,
    text_color: colors.Color = INK,
) -> None:
    pdf.setFillColor(fill_color)
    pdf.roundRect(x, y, width, 26, 8, fill=1, stroke=0)
    pdf.setFillColor(text_color)
    pdf.setFont("Helvetica-Bold", 9)
    pdf.drawCentredString(x + width / 2, y + 8, text)


def _draw_page_one(pdf: canvas.Canvas, page: dict[str, Any]) -> None:
    _slide_frame(pdf, 1, page["title"], "Text-only baseline")
    pdf.setFillColor(MUTED)
    pdf.setFont("Helvetica", 15)
    pdf.drawString(
        58,
        410,
        "A grounded tutor should know which page is visible before answering.",
    )

    y = 348
    accent_colors = (BLUE, TEAL, ORANGE)
    for index, bullet in enumerate(page["source_data"]["bullets"]):
        pdf.setFillColor(accent_colors[index])
        pdf.circle(76, y + 6, 7, fill=1, stroke=0)
        pdf.setFillColor(INK)
        pdf.setFont("Helvetica-Bold", 15)
        pdf.drawString(102, y, bullet["heading"])
        pdf.setFillColor(MUTED)
        pdf.setFont("Helvetica", 12)
        pdf.drawString(102, y - 24, bullet["detail"])
        y -= 92

    _rounded_label(
        pdf,
        58,
        62,
        430,
        "Scope: one page · one question · grounded answer",
        PALE_BLUE,
        BLUE,
    )


def _chart_point(
    x_value: float,
    y_value: float,
    *,
    x_min: float,
    x_max: float,
    y_min: float,
    y_max: float,
    x: float,
    y: float,
    width: float,
    height: float,
) -> tuple[float, float]:
    px = x + (x_value - x_min) / (x_max - x_min) * width
    py = y + (y_value - y_min) / (y_max - y_min) * height
    return px, py


def _draw_line_series(
    pdf: canvas.Canvas,
    points: list[tuple[float, float]],
    color: colors.Color,
    *,
    marker_radius: float = 4,
) -> None:
    pdf.setStrokeColor(color)
    pdf.setLineWidth(3)
    path = pdf.beginPath()
    for index, (px, py) in enumerate(points):
        if index == 0:
            path.moveTo(px, py)
        else:
            path.lineTo(px, py)
    pdf.drawPath(path, stroke=1, fill=0)
    pdf.setFillColor(color)
    for px, py in points:
        pdf.circle(px, py, marker_radius, fill=1, stroke=0)


def _draw_page_two(pdf: canvas.Canvas, page: dict[str, Any]) -> None:
    _slide_frame(pdf, 2, page["title"], "Clear line chart · happy path")
    data = page["source_data"]
    x_values = data["training_examples"]
    model_a = data["model_a_accuracy"]
    model_b = data["model_b_accuracy"]

    chart_x, chart_y, chart_w, chart_h = 112, 112, 700, 276
    y_min, y_max = 50, 100

    pdf.setStrokeColor(GRID)
    pdf.setLineWidth(0.8)
    pdf.setFont("Helvetica", 9)
    pdf.setFillColor(MUTED)
    for tick in range(y_min, y_max + 1, 10):
        py = chart_y + (tick - y_min) / (y_max - y_min) * chart_h
        pdf.line(chart_x, py, chart_x + chart_w, py)
        pdf.drawRightString(chart_x - 12, py - 3, str(tick))

    pdf.setStrokeColor(INK)
    pdf.setLineWidth(1.2)
    pdf.line(chart_x, chart_y, chart_x, chart_y + chart_h)
    pdf.line(chart_x, chart_y, chart_x + chart_w, chart_y)

    for value in x_values:
        px, _ = _chart_point(
            value,
            y_min,
            x_min=min(x_values),
            x_max=max(x_values),
            y_min=y_min,
            y_max=y_max,
            x=chart_x,
            y=chart_y,
            width=chart_w,
            height=chart_h,
        )
        pdf.setFillColor(MUTED)
        pdf.drawCentredString(px, chart_y - 18, str(value))

    pdf.saveState()
    pdf.translate(34, chart_y + chart_h / 2)
    pdf.rotate(90)
    pdf.setFillColor(MUTED)
    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawCentredString(0, 0, "Accuracy (%)")
    pdf.restoreState()
    pdf.setFillColor(MUTED)
    pdf.drawCentredString(
        chart_x + chart_w / 2,
        chart_y - 42,
        "Training examples",
    )

    a_points = [
        _chart_point(
            x_value,
            y_value,
            x_min=min(x_values),
            x_max=max(x_values),
            y_min=y_min,
            y_max=y_max,
            x=chart_x,
            y=chart_y,
            width=chart_w,
            height=chart_h,
        )
        for x_value, y_value in zip(x_values, model_a, strict=True)
    ]
    b_points = [
        _chart_point(
            x_value,
            y_value,
            x_min=min(x_values),
            x_max=max(x_values),
            y_min=y_min,
            y_max=y_max,
            x=chart_x,
            y=chart_y,
            width=chart_w,
            height=chart_h,
        )
        for x_value, y_value in zip(x_values, model_b, strict=True)
    ]
    _draw_line_series(pdf, a_points, BLUE)
    _draw_line_series(pdf, b_points, ORANGE)

    pdf.setFillColor(WHITE)
    pdf.roundRect(704, 410, 178, 62, 8, fill=1, stroke=0)
    pdf.setStrokeColor(GRID)
    pdf.roundRect(704, 410, 178, 62, 8, fill=0, stroke=1)
    pdf.setStrokeColor(BLUE)
    pdf.setLineWidth(3)
    pdf.line(722, 452, 754, 452)
    pdf.setFillColor(INK)
    pdf.setFont("Helvetica", 10)
    pdf.drawString(764, 448, "Model A")
    pdf.setStrokeColor(ORANGE)
    pdf.line(722, 430, 754, 430)
    pdf.setFillColor(INK)
    pdf.drawString(764, 426, "Model B")


def _draw_arrow(
    pdf: canvas.Canvas,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
) -> None:
    pdf.setStrokeColor(MUTED)
    pdf.setFillColor(MUTED)
    pdf.setLineWidth(2)
    pdf.line(x1, y1, x2, y2)
    pdf.saveState()
    pdf.translate(x2, y2)
    pdf.rotate(-90)
    arrow = pdf.beginPath()
    arrow.moveTo(0, 0)
    arrow.lineTo(-6, -10)
    arrow.lineTo(6, -10)
    arrow.close()
    pdf.drawPath(arrow, fill=1, stroke=0)
    pdf.restoreState()


def _draw_page_three(pdf: canvas.Canvas, page: dict[str, Any]) -> None:
    _slide_frame(pdf, 3, page["title"], "Process diagram")
    steps = page["source_data"]["steps"]
    box_width = 138
    box_height = 92
    gap = 32
    start_x = 52
    y = 225
    fills = (PALE_BLUE, PALE_GREEN, PALE_ORANGE, PALE_BLUE, PALE_GREEN)
    strokes = (BLUE, TEAL, ORANGE, PURPLE, TEAL)

    for index, step in enumerate(steps):
        x = start_x + index * (box_width + gap)
        pdf.setFillColor(fills[index])
        pdf.setStrokeColor(strokes[index])
        pdf.setLineWidth(1.6)
        pdf.roundRect(x, y, box_width, box_height, 12, fill=1, stroke=1)
        pdf.setFillColor(strokes[index])
        pdf.setFont("Helvetica-Bold", 10)
        pdf.drawCentredString(x + box_width / 2, y + 62, f"0{index + 1}")
        pdf.setFillColor(INK)
        pdf.setFont("Helvetica-Bold", 15)
        pdf.drawCentredString(x + box_width / 2, y + 36, step["name"])
        pdf.setFillColor(MUTED)
        pdf.setFont("Helvetica", 8)
        pdf.drawCentredString(x + box_width / 2, y + 17, step["detail"])
        if index < len(steps) - 1:
            _draw_arrow(
                pdf,
                x + box_width + 5,
                y + box_height / 2,
                x + box_width + gap - 8,
                y + box_height / 2,
            )

    pdf.setFillColor(INK)
    pdf.setFont("Helvetica-Bold", 14)
    pdf.drawString(56, 402, "Question enters on the left; a grounded answer exits on the right.")
    _rounded_label(
        pdf,
        293,
        116,
        374,
        "Evidence travels with the generated answer",
        PALE_GREEN,
        TEAL,
    )


def _draw_page_four(pdf: canvas.Canvas, page: dict[str, Any]) -> None:
    _slide_frame(pdf, 4, page["title"], "Structured table")
    rows = page["source_data"]["rows"]
    columns = (
        ("Retrieval strategy", 300),
        ("Answer accuracy (%)", 210),
        ("Median latency (ms)", 210),
    )
    table_x = 112
    table_top = 397
    row_height = 58

    x = table_x
    for heading, width in columns:
        pdf.setFillColor(NAVY)
        pdf.rect(x, table_top - row_height, width, row_height, fill=1, stroke=0)
        pdf.setFillColor(WHITE)
        pdf.setFont("Helvetica-Bold", 11)
        pdf.drawCentredString(x + width / 2, table_top - 34, heading)
        x += width

    for row_index, row in enumerate(rows):
        y = table_top - (row_index + 2) * row_height
        pdf.setFillColor(WHITE if row_index % 2 == 0 else colors.HexColor("#F7F9FC"))
        pdf.rect(table_x, y, sum(width for _, width in columns), row_height, fill=1, stroke=0)
        values = (
            row["strategy"],
            str(row["answer_accuracy_pct"]),
            str(row["median_latency_ms"]),
        )
        x = table_x
        for value, (_, width) in zip(values, columns, strict=True):
            pdf.setFillColor(INK)
            pdf.setFont("Helvetica-Bold" if row["strategy"] == "Hybrid" else "Helvetica", 12)
            pdf.drawCentredString(x + width / 2, y + 22, value)
            x += width

    pdf.setStrokeColor(GRID)
    pdf.rect(
        table_x,
        table_top - (len(rows) + 1) * row_height,
        sum(width for _, width in columns),
        (len(rows) + 1) * row_height,
        fill=0,
        stroke=1,
    )
    _rounded_label(
        pdf,
        112,
        88,
        306,
        "Synthetic benchmark · 500 queries",
        PALE_ORANGE,
        ORANGE,
    )


def _draw_page_five(pdf: canvas.Canvas, page: dict[str, Any]) -> None:
    _slide_frame(pdf, 5, page["title"], "Multiple visual components")
    data = page["source_data"]

    left_x, base_y = 68, 112
    panel_w, panel_h = 376, 280
    pdf.setFillColor(colors.HexColor("#F8FAFD"))
    pdf.roundRect(left_x, 92, panel_w, 338, 12, fill=1, stroke=0)
    pdf.setFillColor(INK)
    pdf.setFont("Helvetica-Bold", 14)
    pdf.drawString(left_x + 20, 402, "Panel A · Answer quality")
    pdf.setFillColor(MUTED)
    pdf.setFont("Helvetica", 9)
    pdf.drawString(left_x + 20, 384, "Score out of 100")

    bar_values = data["quality_scores"]
    bar_colors = (MUTED, BLUE, TEAL)
    bar_width = 70
    gap = 38
    chart_height = 220
    for index, item in enumerate(bar_values):
        x = left_x + 34 + index * (bar_width + gap)
        height = item["score"] / 100 * chart_height
        pdf.setFillColor(bar_colors[index])
        pdf.roundRect(x, base_y, bar_width, height, 5, fill=1, stroke=0)
        pdf.setFillColor(INK)
        pdf.setFont("Helvetica-Bold", 11)
        pdf.drawCentredString(x + bar_width / 2, base_y + height + 10, str(item["score"]))
        pdf.setFillColor(MUTED)
        pdf.setFont("Helvetica", 8)
        pdf.drawCentredString(x + bar_width / 2, base_y - 16, item["label_line_1"])
        pdf.drawCentredString(x + bar_width / 2, base_y - 28, item["label_line_2"])

    right_x = 516
    pdf.setFillColor(colors.HexColor("#F8FAFD"))
    pdf.roundRect(right_x, 92, panel_w, 338, 12, fill=1, stroke=0)
    pdf.setFillColor(INK)
    pdf.setFont("Helvetica-Bold", 14)
    pdf.drawString(right_x + 20, 402, "Panel B · Response latency")
    pdf.setFillColor(MUTED)
    pdf.setFont("Helvetica", 9)
    pdf.drawString(right_x + 20, 384, "Milliseconds by test run")

    chart_x, chart_y, chart_w, chart_h = right_x + 48, 132, 280, 210
    latency_values = data["latency_ms"]
    runs = list(range(1, len(latency_values) + 1))
    for tick in (1000, 1500, 2000, 2500, 3000):
        py = chart_y + (tick - 1000) / 2000 * chart_h
        pdf.setStrokeColor(GRID)
        pdf.line(chart_x, py, chart_x + chart_w, py)
        pdf.setFillColor(MUTED)
        pdf.setFont("Helvetica", 8)
        pdf.drawRightString(chart_x - 8, py - 3, str(tick))

    points = [
        _chart_point(
            run,
            value,
            x_min=1,
            x_max=len(runs),
            y_min=1000,
            y_max=3000,
            x=chart_x,
            y=chart_y,
            width=chart_w,
            height=chart_h,
        )
        for run, value in zip(runs, latency_values, strict=True)
    ]
    _draw_line_series(pdf, points, PURPLE)
    for run in runs:
        px, _ = _chart_point(
            run,
            1000,
            x_min=1,
            x_max=len(runs),
            y_min=1000,
            y_max=3000,
            x=chart_x,
            y=chart_y,
            width=chart_w,
            height=chart_h,
        )
        pdf.setFillColor(MUTED)
        pdf.drawCentredString(px, chart_y - 16, str(run))


def _draw_page_six(pdf: canvas.Canvas, page: dict[str, Any]) -> None:
    _slide_frame(pdf, 6, page["title"], "Intentional low-confidence case")
    data = page["source_data"]
    chart_x, chart_y, chart_w, chart_h = 146, 118, 660, 282

    for index in range(6):
        py = chart_y + index / 5 * chart_h
        pdf.setStrokeColor(GRID)
        pdf.line(chart_x, py, chart_x + chart_w, py)

    pdf.setStrokeColor(INK)
    pdf.setLineWidth(1.2)
    pdf.line(chart_x, chart_y, chart_x, chart_y + chart_h)
    pdf.line(chart_x, chart_y, chart_x + chart_w, chart_y)

    runs = data["runs"]
    for run in runs:
        px, _ = _chart_point(
            run,
            0,
            x_min=min(runs),
            x_max=max(runs),
            y_min=0,
            y_max=100,
            x=chart_x,
            y=chart_y,
            width=chart_w,
            height=chart_h,
        )
        pdf.setFillColor(MUTED)
        pdf.setFont("Helvetica", 9)
        pdf.drawCentredString(px, chart_y - 18, str(run))

    series_colors = (BLUE, ORANGE)
    for values, color in zip(
        (data["unnamed_series_1"], data["unnamed_series_2"]),
        series_colors,
        strict=True,
    ):
        points = [
            _chart_point(
                run,
                value,
                x_min=min(runs),
                x_max=max(runs),
                y_min=0,
                y_max=100,
                x=chart_x,
                y=chart_y,
                width=chart_w,
                height=chart_h,
            )
            for run, value in zip(runs, values, strict=True)
        ]
        _draw_line_series(pdf, points, color)

    pdf.setFillColor(MUTED)
    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawCentredString(chart_x + chart_w / 2, chart_y - 42, "Run")

    _rounded_label(
        pdf,
        220,
        62,
        520,
        "Series names and y-axis unit intentionally omitted",
        PALE_ORANGE,
        ORANGE,
    )


def generate_demo_pdf(output_path: Path = OUTPUT_PATH) -> Path:
    """Generate the deck and return the resolved output path."""

    ground_truth = _load_ground_truth()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    pdf = canvas.Canvas(
        str(output_path),
        pagesize=(PAGE_WIDTH, PAGE_HEIGHT),
        pageCompression=1,
    )
    pdf.setTitle("VLearn Visual Slide Assistant · Synthetic Demo")
    pdf.setAuthor("Synthetic generator - no student data")
    pdf.setSubject("Six-page multimodal slide-analysis demo")

    draw_functions = (
        _draw_page_one,
        _draw_page_two,
        _draw_page_three,
        _draw_page_four,
        _draw_page_five,
        _draw_page_six,
    )
    for page_number, draw_page in enumerate(draw_functions, start=1):
        draw_page(pdf, _page_data(ground_truth, page_number))
        pdf.showPage()

    pdf.save()
    return output_path.resolve()


if __name__ == "__main__":
    generated_path = generate_demo_pdf()
    print(f"Generated synthetic demo PDF: {generated_path}")
