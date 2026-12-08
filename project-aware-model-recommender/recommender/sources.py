from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .normalize import merge_route_evidence, normalize_source
from .security import SafeFetcher

PACKAGE_ROOT = Path(__file__).resolve().parent.parent
CONFIG_ROOT = PACKAGE_ROOT / "config"
SOURCE_FILES = (
    CONFIG_ROOT / "model-feeds.json",
    CONFIG_ROOT / "reference-sources.json",
    CONFIG_ROOT / "benchmark-sources.json",
)


def load_sources() -> list[dict[str, Any]]:
    sources: list[dict[str, Any]] = []
    for path in SOURCE_FILES:
        data = json.loads(path.read_text(encoding="utf-8"))
        sources.extend(data["sources"])
    return sources


def collect_sources(source_ids: list[str] | None = None) -> dict[str, Any]:
    sources = load_sources()
    selected = set(source_ids or [])
    fetcher = SafeFetcher()
    records: list[dict[str, Any]] = []
    report: list[dict[str, Any]] = []
    now = datetime.now(timezone.utc).isoformat()
    for source in sources:
        if selected and source["id"] not in selected:
            report.append({"source_id": source["id"], "status": "not-requested", "detail": "Not selected for this refresh."})
            continue
        if source.get("kind") != "machine_catalogue":
            report.append({"source_id": source["id"], "status": "reference-only", "detail": "Not automatically fetched by V1."})
            continue
        try:
            result = fetcher.get_json(source["url"])
            parsed = normalize_source(result.body, source)
            if not parsed:
                raise ValueError("Catalogue returned no model/provider records; previous cache must not be replaced with an empty snapshot")
            for item in parsed:
                item["source_checked_at"] = now
            records.extend(parsed)
            report.append({
                "source_id": source["id"],
                "status": "success",
                "records": len(parsed),
                "http_status": result.status,
                "content_type": result.content_type,
                "checked_at": now,
            })
        except Exception as exc:  # sanitized: never print URLs containing credentials or response bodies
            report.append({
                "source_id": source["id"],
                "status": "failed",
                "error_type": type(exc).__name__,
                "detail": str(exc)[:240],
                "checked_at": now,
            })
    # Merge only exact canonical-provider + exact API model ID matches. Keep every source in evidence_sources.
    unique = merge_route_evidence(records)
    return {
        "schema_version": 1,
        "generated_at": now,
        "record_count": len(unique),
        "raw_record_count": len(records),
        "sources": report,
        "routes": unique,
        "disclaimer": "Catalogue records are leads with source-specific evidence. This tool does not equate directory claims, zero price, successful inference, and a user's free account entitlement.",
    }
