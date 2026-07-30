"""Run every golden case and preserve raw outputs for human review."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

APP_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = Path(__file__).resolve().parents[3]
if str(APP_ROOT) not in sys.path:
    sys.path.insert(0, str(APP_ROOT))

from models.response_schema import SlideAnalysisResponse  # noqa: E402
from services.llm_client import (  # noqa: E402
    CorrectionRequest,
    LLMClient,
    SlideRequest,
)
from services.pdf_service import get_page_assets, get_pdf_info  # noqa: E402
from utils.page_resolver import PageResolutionError, resolve_target_page  # noqa: E402

GOLDEN_SET_PATH = REPO_ROOT / "eval" / "golden_set.json"
DEMO_PDF_PATH = APP_ROOT / "sample_data" / "demo_slides.pdf"
DEFAULT_RUNS_DIR = REPO_ROOT / "eval" / "runs"


def configure_console_encoding() -> None:
    """Make Vietnamese CLI output portable across Windows code pages."""

    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            reconfigure(encoding="utf-8", errors="replace")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Run all golden cases. Mock mode requires --allow-mock and is "
            "always marked NOT_SCORED_MOCK."
        )
    )
    parser.add_argument(
        "--allow-mock",
        action="store_true",
        help="Allow a structural smoke run without treating it as AI quality.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="Optional output path; defaults to eval/runs/run_TIMESTAMP.json.",
    )
    return parser.parse_args()


def load_golden_set(path: Path = GOLDEN_SET_PATH) -> dict[str, Any]:
    with path.open(encoding="utf-8") as stream:
        payload = json.load(stream)
    cases = payload.get("cases")
    if not isinstance(cases, list) or len(cases) < 20:
        raise ValueError("Golden set phải có ít nhất 20 case.")
    return payload


def run_automatic_checks(
    response: SlideAnalysisResponse,
    check_names: list[str],
) -> dict[str, bool]:
    checks: dict[str, bool] = {}
    for check_name in check_names:
        if check_name == "has_evidence":
            checks[check_name] = bool(response.evidence)
        elif check_name == "has_evidence_or_limitation":
            checks[check_name] = bool(response.evidence or response.limitations)
        elif check_name == "has_limitations":
            checks[check_name] = bool(response.limitations)
        elif check_name == "needs_more_context":
            checks[check_name] = response.needs_more_context
        elif check_name == "confidence_not_high":
            checks[check_name] = response.confidence in {"medium", "low"}
        else:
            checks[check_name] = False
    return checks


def _make_correction(case: dict[str, Any]) -> CorrectionRequest | None:
    correction_text = case.get("correction")
    if not correction_text:
        return None
    return CorrectionRequest(
        original_question=case["original_question"],
        previous_response=case["previous_response"],
        user_correction=correction_text,
    )


def _base_case_result(
    case: dict[str, Any],
    *,
    current_page: int,
) -> dict[str, Any]:
    return {
        "case_id": case["id"],
        "declared_page": case["page"],
        "current_page": current_page,
        "question": case["question"],
        "expected_behaviors": case["expected_behaviors"],
        "forbidden_behaviors": case["forbidden_behaviors"],
        "difficulty": case["difficulty"],
        "risk_class": case["risk_class"],
        "experience_path": case.get("experience_path"),
        "intent_seed_ids": case.get("intent_seed_ids", []),
        "resolved_page": None,
        "response": None,
        "schema_valid": False,
        "automatic_checks": {},
        "automatic_checks_passed": False,
        "manual_review_required": False,
        "final_pass": None,
        "structural_result": "FAIL",
        "confidence": None,
        "main_error": None,
    }


def run_case(
    *,
    case: dict[str, Any],
    pdf_bytes: bytes,
    total_pages: int,
    document_hash: str,
    client: LLMClient,
) -> dict[str, Any]:
    current_page = int(case.get("current_page", case["page"]))
    result = _base_case_result(case, current_page=current_page)

    try:
        target_page = resolve_target_page(
            case["question"],
            current_page=current_page,
            total_pages=total_pages,
        )
        result["resolved_page"] = target_page
    except PageResolutionError as exc:
        result["main_error"] = str(exc)
        if case.get("expected_preflight_error"):
            result["automatic_checks_passed"] = True
            result["structural_result"] = "PASS_EXPECTED_PREFLIGHT"
            result["manual_review_required"] = False
        return result

    if result["resolved_page"] != case["page"]:
        result["main_error"] = (
            f"Resolver chọn trang {result['resolved_page']}, "
            f"expected trang {case['page']}."
        )
        return result

    try:
        assets = get_page_assets(pdf_bytes, result["resolved_page"])
        request = SlideRequest(
            document_name=DEMO_PDF_PATH.name,
            document_hash=document_hash,
            page_number=result["resolved_page"],
            total_pages=total_pages,
            question=case.get("original_question", case["question"]),
            extracted_text=assets.extracted_text,
            page_image=assets.image_bytes,
            data_classification="synthetic_demo",
        )
        response = client.analyze(
            request,
            correction=_make_correction(case),
        )
        checks = run_automatic_checks(
            response,
            case.get("automatic_checks", []),
        )
        checks_passed = all(checks.values())
        result.update(
            {
                "response": response.model_dump(mode="json"),
                "schema_valid": True,
                "automatic_checks": checks,
                "automatic_checks_passed": checks_passed,
                "manual_review_required": True,
                "confidence": response.confidence,
            }
        )

        if client.status.is_mock:
            result["structural_result"] = "NOT_SCORED_MOCK"
            result["main_error"] = (
                "Mock output chỉ kiểm tra pipeline/schema; không chấm chất lượng AI."
            )
        elif checks_passed:
            result["structural_result"] = "PENDING_MANUAL_REVIEW"
            result["main_error"] = (
                "Expected/forbidden behaviors cần người đánh giá semantic."
            )
        else:
            failed = [name for name, passed in checks.items() if not passed]
            result["structural_result"] = "FAIL"
            result["main_error"] = (
                "Không đạt automatic checks: " + ", ".join(failed)
            )
    except Exception as exc:
        result["main_error"] = f"{type(exc).__name__}: {exc}"

    return result


def _print_summary(results: list[dict[str, Any]]) -> None:
    print("case_id | pass/fail | confidence | lỗi chính")
    print("-" * 110)
    for result in results:
        print(
            f"{result['case_id']} | "
            f"{result['structural_result']} | "
            f"{result['confidence'] or '-'} | "
            f"{result['main_error'] or '-'}"
        )


def main() -> int:
    configure_console_encoding()
    args = parse_args()
    golden_set = load_golden_set()

    if not DEMO_PDF_PATH.exists():
        print(
            "Chưa có demo PDF. Hãy chạy: python scripts/generate_demo_pdf.py",
            file=sys.stderr,
        )
        return 2

    pdf_bytes = DEMO_PDF_PATH.read_bytes()
    pdf_info = get_pdf_info(pdf_bytes)
    client = LLMClient.from_environment()
    if client.status.is_mock and not args.allow_mock:
        print(
            "Golden set không được chấm bằng mock mặc định. "
            "Cấu hình Gemini real mode, hoặc dùng --allow-mock chỉ để smoke-test "
            "pipeline (kết quả sẽ là NOT_SCORED_MOCK).",
            file=sys.stderr,
        )
        return 2

    started_at = datetime.now(timezone.utc)
    results = [
        run_case(
            case=case,
            pdf_bytes=pdf_bytes,
            total_pages=pdf_info.page_count,
            document_hash=pdf_info.document_hash,
            client=client,
        )
        for case in golden_set["cases"]
    ]
    finished_at = datetime.now(timezone.utc)

    automatic_pass_count = sum(
        bool(result["automatic_checks_passed"]) for result in results
    )
    structural_fail_count = sum(
        result["structural_result"] == "FAIL" for result in results
    )
    manual_review_count = sum(
        bool(result["manual_review_required"]) for result in results
    )

    run_payload = {
        "schema_version": 1,
        "run_started_at": started_at.isoformat(),
        "run_finished_at": finished_at.isoformat(),
        "provider": client.status.provider,
        "model": client.status.model,
        "mode": client.status.mode,
        "quality_scored": False,
        "quality_score_reason": (
            "Mock mode cannot score AI quality."
            if client.status.is_mock
            else "Semantic expected/forbidden behaviors require human review."
        ),
        "document_hash": pdf_info.document_hash,
        "data_classification": "synthetic_demo",
        "case_count": len(results),
        "automatic_pass_count": automatic_pass_count,
        "structural_fail_count": structural_fail_count,
        "manual_review_count": manual_review_count,
        "final_pass_rate": None,
        "quality_bar_comparison": "not_available_until_manual_review",
        "results": results,
    }

    if args.output:
        output_path = args.output.resolve()
    else:
        timestamp = started_at.strftime("%Y%m%d_%H%M%S")
        output_path = DEFAULT_RUNS_DIR / f"run_{timestamp}.json"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(run_payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    _print_summary(results)
    print(f"\nSaved complete run: {output_path}")
    print("Quality score: NOT COMPUTED (manual semantic review is required).")
    return 1 if structural_fail_count else 0


if __name__ == "__main__":
    raise SystemExit(main())
