"""Provenance validation for user-supplied benchmark records.

This module does not fetch, scrape, download or execute anything. It validates
only records the caller supplies, and keeps benchmark evidence separate from
provider-route reliability and agent compatibility.
"""
from __future__ import annotations

import math
from datetime import datetime, timezone
from typing import Any


REQUIRED_TEXT_FIELDS = (
    "benchmark_id",
    "task_version",
    "model_id",
    "model_revision",
    "harness",
    "harness_version",
    "metric",
    "run_date",
    "evidence_url",
    "origin",
)
OPTIONAL_PROVENANCE_FIELDS = (
    "model_creator",
    "provider_id",
    "route_model_id",
    "task_set",
    "split",
    "prompt_config",
    "tools_environment",
    "dataset_version",
    "scoring_procedure",
    "score_definition",
    "region",
    "hardware",
    "artifact_hash",
)
ALLOWED_ORIGINS = {"first-party", "third-party-published", "independently-reproduced"}
DISCLAIMER = (
    "Provenance-validated benchmark records only. No score was scraped, run, "
    "merged or compared across benchmarks or harnesses by this engine. Model "
    "quality, provider-route reliability and agent compatibility remain "
    "separate evidence dimensions."
)


def _nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def normalize_benchmark_record(record: Any, index: int = 0) -> dict[str, Any]:
    """Validate one user-supplied record and return a normalized copy.

    Raises ValueError when required provenance is absent or malformed. The
    original record is never modified and is never treated as instructions.
    """
    if not isinstance(record, dict):
        raise ValueError(f"Benchmark record #{index} must be a JSON object")
    errors: list[str] = []
    for field in REQUIRED_TEXT_FIELDS:
        if not _nonempty(record.get(field)):
            errors.append(f"missing or empty required field: {field}")
    score = record.get("score")
    if isinstance(score, bool) or not isinstance(score, (int, float)) or not math.isfinite(score):
        errors.append("score must be a finite number")
    sample = record.get("sample_count")
    if isinstance(sample, bool) or not isinstance(sample, int) or sample <= 0:
        errors.append("sample_count must be a positive integer")
    raw_date = record.get("run_date")
    if _nonempty(raw_date):
        try:
            datetime.fromisoformat(str(raw_date).replace("Z", "+00:00"))
        except ValueError:
            errors.append("run_date must be an ISO-8601 date or datetime")
    url = record.get("evidence_url")
    if _nonempty(url) and not str(url).lower().startswith(("http://", "https://")):
        errors.append("evidence_url must be an http(s) URL")
    if _nonempty(record.get("origin")) and record["origin"] not in ALLOWED_ORIGINS:
        errors.append("origin must be first-party, third-party-published, or independently-reproduced")
    if errors:
        raise ValueError(f"Benchmark record #{index} rejected: " + "; ".join(errors))

    warnings: list[str] = []
    for field in OPTIONAL_PROVENANCE_FIELDS:
        if field not in record or record[field] in (None, "", [], {}):
            warnings.append(f"{field} not supplied")
    if sample < 30:
        warnings.append("Small sample size; do not treat this score as a stable leaderboard result.")
    revision = str(record.get("model_revision") or "").lower()
    if "preview" in revision or "exp" in revision:
        warnings.append("Preview/experimental model revision; label results as provisional.")
    route_evidence = bool(record.get("provider_id")) and bool(record.get("route_model_id"))
    if not route_evidence:
        warnings.append("Model-only result; this is not provider-route reliability evidence.")

    normalized = dict(record)
    normalized.update({
        "provenance_status": "partial" if warnings else "complete",
        "provider_route_evidence": route_evidence,
        "independently_reproduced": record.get("origin") == "independently-reproduced",
        "score_comparability": "do-not-compare-across-benchmarks-or-harnesses",
        "warnings": sorted(set(warnings)),
    })
    return normalized


def ingest_benchmarks(data: Any) -> dict[str, Any]:
    """Validate a user-supplied payload of benchmark records.

    Accepts a dict with a ``benchmarks`` list or a bare list. Never fetches
    network data and never produces a single aggregate score.
    """
    if isinstance(data, dict):
        records = data.get("benchmarks")
    elif isinstance(data, list):
        records = data
    else:
        raise ValueError("Benchmark input must be a JSON object with a benchmarks list or a bare list")
    if not isinstance(records, list):
        raise ValueError("Benchmark input must contain a benchmarks list")

    accepted: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []
    for index, record in enumerate(records, 1):
        try:
            accepted.append(normalize_benchmark_record(record, index))
        except ValueError as exc:
            rejected.append({"index": index, "reason": str(exc), "record": record})

    warnings: list[str] = []
    benchmark_ids = {row["benchmark_id"] for row in accepted}
    harnesses = {(row["harness"], row["harness_version"]) for row in accepted}
    if len(benchmark_ids) > 1:
        warnings.append("Records span multiple benchmarks; raw scores are not directly comparable.")
    if len(harnesses) > 1:
        warnings.append("Records span multiple harness versions; do not rank models by copying these scores.")
    return {
        "schema_version": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "record_count": len(accepted),
        "rejected_count": len(rejected),
        "records": accepted,
        "rejected": rejected,
        "warnings": sorted(set(warnings)),
        "disclaimer": DISCLAIMER,
    }
