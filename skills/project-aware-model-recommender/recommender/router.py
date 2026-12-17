"""Deterministic failover planning from already-screened candidates.

This module performs no network calls, launches no processes, and never
switches a host model automatically. It only proposes an ordered list of
candidates that have already passed the evidence/compatibility screen, so a
human or host can decide what to use.
"""
from __future__ import annotations

from typing import Any


LIMITATION = (
    "This is an offline failover plan from cached evidence, not an automatic "
    "router. A plan does not prove current availability, free entitlement, "
    "remaining quota, or host-native tool calling. Re-check evidence before use."
)


def build_failover_plan(ranked_routes: list[dict[str, Any]], *, max_routes: int = 3) -> dict[str, Any]:
    """Propose a bounded failover order from ranked candidate records."""
    if not isinstance(max_routes, int) or not 1 <= max_routes <= 10:
        raise ValueError("max_routes must be an integer between 1 and 10")
    eligible: list[dict[str, Any]] = []
    for row in ranked_routes:
        if not isinstance(row, dict):
            continue
        if row.get("stale") is True or row.get("free_status_conflict") is True:
            continue
        if row.get("tool_call") is not True:
            continue
        protocol = str(row.get("api_protocol") or "unknown")
        if protocol == "unknown":
            continue
        if not row.get("model_id") or not row.get("provider_name"):
            continue
        eligible.append(row)
    eligible.sort(key=lambda row: row.get("fit_score", 0), reverse=True)
    plan = []
    for rank, row in enumerate(eligible[:max_routes], 1):
        plan.append({
            "rank": rank,
            "provider": row.get("provider_name"),
            "provider_id": row.get("provider_key") or row.get("source_id"),
            "model_id": row.get("model_id"),
            "api_protocol": row.get("api_protocol"),
            "fit_score": row.get("fit_score"),
            "reason": "Passed the cached evidence/compatibility screen; not a live availability or quota check.",
        })
    warnings = []
    if not plan:
        warnings.append("No candidate passed the screen; do not configure a fallback route.")
    if len(eligible) > len(plan):
        warnings.append("Additional screened candidates exist but were excluded by the plan limit.")
    return {
        "schema_version": 1,
        "route_count": len(plan),
        "plan": plan,
        "warnings": warnings,
        "limitation": LIMITATION,
    }
