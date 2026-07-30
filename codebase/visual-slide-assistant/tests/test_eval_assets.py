"""Static integrity checks for synthetic eval assets."""

from __future__ import annotations

import json
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = APP_ROOT.parents[1]


def test_ground_truth_has_six_synthetic_pages() -> None:
    payload = json.loads(
        (APP_ROOT / "sample_data" / "demo_ground_truth.json").read_text(
            encoding="utf-8"
        )
    )
    assert payload["data_classification"] == "synthetic_demo"
    assert [page["page"] for page in payload["pages"]] == [1, 2, 3, 4, 5, 6]


def test_golden_set_has_required_coverage() -> None:
    payload = json.loads(
        (REPO_ROOT / "eval" / "golden_set.json").read_text(encoding="utf-8")
    )
    cases = payload["cases"]
    risk_counts: dict[str, int] = {}
    for case in cases:
        risk_counts[case["risk_class"]] = risk_counts.get(case["risk_class"], 0) + 1

    assert len(cases) >= 20
    assert risk_counts["normal"] >= 8
    assert risk_counts["source_of_truth"] >= 2
    assert risk_counts["ambiguity"] >= 2
    assert risk_counts["out_of_scope"] >= 2
    assert risk_counts["domain"] >= 2
    assert 2 <= risk_counts["rare"] <= 4
    assert any(case["experience_path"] == "correction" for case in cases)

    provenance = payload["provenance"]
    declared_seed_ids = set(provenance["distinct_intent_seed_ids"])
    used_seed_ids = {
        seed_id
        for case in cases
        for seed_id in case.get("intent_seed_ids", [])
    }
    assert provenance["distinct_intent_seed_count"] == len(declared_seed_ids)
    assert len(declared_seed_ids) >= 10
    assert used_seed_ids == declared_seed_ids
    assert provenance["limitations"]
