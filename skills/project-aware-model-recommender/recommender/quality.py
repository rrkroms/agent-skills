"""Weighted quality scoring from provenance-valid, user-supplied benchmarks.

This is a separate evidence dimension. It never replaces the strict-free /
compatibility screen (fit_score), never scrapes a leaderboard, and never
combines scores from different harnesses, versions or metrics.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


PACKAGE_ROOT = Path(__file__).resolve().parent.parent
POLICY_FILE = PACKAGE_ROOT / "config" / "quality-weights.json"
DISCLAIMER = (
    "Quality score is computed only from user-supplied, provenance-valid "
    "benchmark records with matching harness, version and metric. It is not a "
    "provider-route reliability score, not proof of free access, and is kept "
    "separate from the fit_score screen. Unknown categories stay unknown."
)


def load_quality_policy() -> dict[str, Any]:
    return json.loads(POLICY_FILE.read_text(encoding="utf-8"))


def score_quality(records: list[dict[str, Any]]) -> dict[str, Any]:
    policy = load_quality_policy()
    weights: dict[str, float] = policy["weights"]
    scales: dict[str, float] = policy["score_scales"]
    warnings: list[str] = []
    grouped: dict[tuple[str, str], dict[str, list[tuple[float, tuple[Any, ...]]]]] = {}

    for record in records:
        category = record.get("category")
        if category not in weights:
            warnings.append(f"Record for {record.get('model_id')} has no supported quality category; skipped.")
            continue
        score = record.get("score")
        if isinstance(score, bool) or not isinstance(score, (int, float)):
            warnings.append(f"Record for {record.get('model_id')} has an invalid score; skipped.")
            continue
        scale = record.get("score_scale") or "percent-0-100"
        if scale not in scales:
            warnings.append(f"Record for {record.get('model_id')} has an unknown score_scale; skipped.")
            continue
        harness_key = (
            record.get("harness"), record.get("harness_version"),
            record.get("metric"), record.get("sample_count"),
        )
        key = (str(record.get("model_id")), str(record.get("model_revision")))
        grouped.setdefault(key, {}).setdefault(category, []).append((float(score) * scales[scale], harness_key))

    results: list[dict[str, Any]] = []
    for (model_id, revision), categories in grouped.items():
        per_category: dict[str, float] = {}
        for category, values in categories.items():
            if len({item[1] for item in values}) > 1:
                warnings.append(f"Mixed harness/version/metric for {model_id} in {category}; category excluded.")
                continue
            per_category[category] = round(sum(item[0] for item in values) / len(values), 2)
        coverage = sum(weights[category] for category in per_category)
        weighted_points = sum(weights[category] * value for category, value in per_category.items())
        quality_score = round(weighted_points / coverage, 2) if coverage > 0 else 0.0
        results.append({
            "model_id": model_id,
            "model_revision": revision,
            "quality_score": quality_score,
            "coverage_percent": round(coverage * 100, 1),
            "weighted_points": round(weighted_points, 2),
            "categories": per_category,
            "missing_categories": sorted(set(weights) - set(per_category)),
        })
    results.sort(key=lambda row: (row["quality_score"], row["coverage_percent"]), reverse=True)
    return {
        "schema_version": 1,
        "model_count": len(results),
        "results": results,
        "warnings": sorted(set(warnings)),
        "disclaimer": DISCLAIMER,
    }
