"""Export one sanitized trace from explicitly permitted data."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

APP_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_TRACE_FILE = APP_ROOT / "logs" / "ai_trace.jsonl"
DEFAULT_OUTPUT = REPO_ROOT / "eval" / "ai_trace_demo.json"
EXPORTABLE_CLASSIFICATIONS = {"synthetic_demo", "commit_permitted"}


def configure_console_encoding() -> None:
    """Make Vietnamese CLI output portable across Windows code pages."""

    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            reconfigure(encoding="utf-8", errors="replace")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Export a selected trace only when its data classification is "
            "synthetic_demo or commit_permitted."
        )
    )
    parser.add_argument(
        "--trace-file",
        type=Path,
        default=DEFAULT_TRACE_FILE,
    )
    parser.add_argument(
        "--index",
        type=int,
        default=-1,
        help="Index within exportable traces; -1 selects the latest.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
    )
    parser.add_argument(
        "--allow-mock",
        action="store_true",
        help=(
            "Allow exporting a clearly labeled mock trace for local pipeline "
            "inspection. Omit this flag for submission evidence."
        ),
    )
    return parser.parse_args()


def load_exportable_traces(trace_file: Path) -> list[dict[str, Any]]:
    if not trace_file.exists():
        raise FileNotFoundError(
            f"Không tìm thấy trace file: {trace_file}. Hãy chạy một AI call thật "
            "hoặc một mock smoke call trên PDF synthetic trước."
        )

    traces: list[dict[str, Any]] = []
    with trace_file.open(encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, start=1):
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"Trace JSONL lỗi tại dòng {line_number}."
                ) from exc
            if record.get("data_classification") in EXPORTABLE_CLASSIFICATIONS:
                traces.append(record)
    return traces


def main() -> int:
    configure_console_encoding()
    args = parse_args()
    exportable = load_exportable_traces(args.trace_file.resolve())
    if not exportable:
        raise ValueError(
            "Không có trace synthetic_demo/commit_permitted để export. "
            "Script không export trace từ user upload chưa được phép commit."
        )

    try:
        selected = exportable[args.index]
    except IndexError as exc:
        raise IndexError(
            f"Index {args.index} nằm ngoài {len(exportable)} trace exportable."
        ) from exc

    if selected.get("mode") != "real" and not args.allow_mock:
        raise ValueError(
            "Trace được chọn không phải real mode. Không export mock làm evidence; "
            "chỉ dùng --allow-mock để kiểm tra pipeline local."
        )

    payload = {
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "source_trace_file": args.trace_file.name,
        "selection_index": args.index,
        "trace": selected,
    }
    output_path = args.output.resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"Exported trace: {output_path}")
    print(f"Mode: {selected.get('mode')} · model: {selected.get('model')}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (FileNotFoundError, ValueError, IndexError) as exc:
        print(f"Không thể export trace: {exc}", file=sys.stderr)
        raise SystemExit(2) from None
