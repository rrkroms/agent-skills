from __future__ import annotations

import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

CACHE_DIR = Path(os.environ.get("LOCALAPPDATA", Path.home() / ".cache")) / "ProjectAwareModelRecommender"
LEDGER = CACHE_DIR / "usage-ledger.json"


def _load() -> dict[str, Any]:
    if not LEDGER.exists():
        return {"schema_version": 1, "events": []}
    return json.loads(LEDGER.read_text(encoding="utf-8"))


def record_usage(provider: str, model_id: str, input_tokens: int, output_tokens: int, requests: int = 1) -> dict[str, Any]:
    if min(input_tokens, output_tokens, requests) < 0 or requests == 0:
        raise ValueError("Token counts must be non-negative and requests must be greater than zero")
    data = _load()
    event = {
        "provider": provider,
        "model_id": model_id,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "total_tokens": input_tokens + output_tokens,
        "requests": requests,
        "recorded_at": datetime.now(timezone.utc).isoformat(),
        "recorded_by": "user-or-agent-supplied-usage-metadata",
    }
    data["events"].append(event)
    data["events"] = data["events"][-10000:]
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    temp = LEDGER.with_suffix(".tmp")
    temp.write_text(json.dumps(data, indent=2), encoding="utf-8")
    temp.replace(LEDGER)
    return event


def record_imported_event(event: dict[str, Any]) -> dict[str, Any]:
    """Append an explicitly validated host-export event to the local ledger."""
    data = _load()
    stored = dict(event)
    stored["recorded_by"] = "host-export-intake"
    stored["total_tokens"] = int(stored["input_tokens"]) + int(stored["output_tokens"])
    data["events"].append(stored)
    data["events"] = data["events"][-10000:]
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    temp = LEDGER.with_suffix(".tmp")
    temp.write_text(json.dumps(data, indent=2), encoding="utf-8")
    temp.replace(LEDGER)
    return stored


def usage_summary(period_days: int = 1, provider: str | None = None, model_id: str | None = None) -> dict[str, Any]:
    if period_days not in {1, 7, 30}:
        raise ValueError("Supported usage windows: 1, 7 or 30 rolling days")
    cutoff = datetime.now(timezone.utc) - timedelta(days=period_days)
    events = _load().get("events", [])
    selected = []
    for event in events:
        try:
            recorded = datetime.fromisoformat(event["recorded_at"])
        except (ValueError, KeyError, TypeError):
            continue
        if recorded >= cutoff and (provider is None or event.get("provider") == provider) and (model_id is None or event.get("model_id") == model_id):
            selected.append(event)
    return {
        "period_days": period_days,
        "provider": provider,
        "model_id": model_id,
        "requests": sum(int(x.get("requests", 0)) for x in selected),
        "input_tokens": sum(int(x.get("input_tokens", 0)) for x in selected),
        "output_tokens": sum(int(x.get("output_tokens", 0)) for x in selected),
        "total_tokens": sum(int(x.get("total_tokens", 0)) for x in selected),
        "events": len(selected),
        "ledger": str(LEDGER),
        "limitations": [
            "This ledger does not intercept OpenCode/OpenClaude/Claude Code traffic in V1.",
            "Only usage events explicitly recorded or imported by the user are counted.",
            "Provider reset times may not align with rolling 24-hour windows.",
            "Unknown published quotas remain unknown; remaining quota is not fabricated.",
        ],
    }


def quota_assessment(provider: str, model_id: str, route: dict[str, Any], request_input_tokens: int, request_output_tokens: int) -> dict[str, Any]:
    """Estimate quota headroom from published limits and manually recorded events."""
    if min(request_input_tokens, request_output_tokens) < 0:
        raise ValueError("Requested token counts must be non-negative")
    now = datetime.now(timezone.utc)
    minute_cutoff = now - timedelta(seconds=60)
    day_cutoff = now - timedelta(hours=24)
    month_cutoff = now - timedelta(days=30)
    events = _load().get("events", [])
    selected = []
    for event in events:
        if event.get("provider") != provider or event.get("model_id") != model_id:
            continue
        try:
            recorded = datetime.fromisoformat(event["recorded_at"])
        except (ValueError, KeyError, TypeError):
            continue
        selected.append((recorded, event))
    minute_events = [e for t, e in selected if t >= minute_cutoff]
    day_events = [e for t, e in selected if t >= day_cutoff]
    month_events = [e for t, e in selected if t >= month_cutoff]
    used_rpm = sum(int(e.get("requests", 0)) for e in minute_events)
    used_tpm = sum(int(e.get("total_tokens", 0)) for e in minute_events)
    used_rpd = sum(int(e.get("requests", 0)) for e in day_events)
    used_tpd = sum(int(e.get("total_tokens", 0)) for e in day_events)
    used_monthly_requests = sum(int(e.get("requests", 0)) for e in month_events)
    request_tokens = request_input_tokens + request_output_tokens
    checks = {}
    for key, limit, used, adding in (
        ("rpm", route.get("rpm"), used_rpm, 1),
        ("tpm", route.get("tpm"), used_tpm, request_tokens),
        ("rpd", route.get("rpd"), used_rpd, 1),
        ("tpd", route.get("tpd"), used_tpd, request_tokens),
        ("monthly_requests", route.get("monthly_requests"), used_monthly_requests, 1),
    ):
        if isinstance(limit, int) and limit > 0:
            remaining = max(0, limit - used)
            checks[key] = {
                "published_limit": limit,
                "recorded_usage": used,
                "requested_increment": adding,
                "estimated_after_request": used + adding,
                "remaining_before_request": remaining,
                "result": "within-published-limit" if used + adding <= limit else "would-exceed-published-limit",
            }
        else:
            checks[key] = {"published_limit": "unknown", "recorded_usage": used, "requested_increment": adding, "result": "unknown"}
    return {
        "provider": provider,
        "model_id": model_id,
        "checked_at": now.isoformat(),
        "rolling_windows": {"rpm_and_tpm": "last 60 seconds", "rpd_and_tpd": "last 24 hours", "monthly_requests": "last 30 days"},
        "checks": checks,
        "request_input_tokens": request_input_tokens,
        "request_output_tokens": request_output_tokens,
        "request_total_tokens": request_tokens,
        "limitation": "The ledger includes only recorded usage. Provider reset clocks may not align with rolling windows; provider-side quotas can be stricter or unpublished. Unknown limits are not guessed.",
    }
