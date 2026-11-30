"""Explicit host-export usage intake.

This module accepts usage events that the user or host agent deliberately
exports. It never reads session databases, hidden conversation stores, `.env`
files, credentials or network traffic, and it never intercepts API calls by
itself. It is the supported intake boundary for a future host plugin/API.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any


TELEMETRY_SCHEMA_VERSION = 1
REQUIRED_EVENT_FIELDS = ("provider", "model_id", "input_tokens", "output_tokens", "requests", "recorded_at")
FORBIDDEN_FIELD_NAMES = {"api_key", "authorization", "token", "secret", "password", "credential"}
LIMITATION = (
    "Events are accepted only from an explicit user/host export. This engine "
    "does not intercept API traffic, read hidden conversation stores, or infer "
    "remaining provider quota. Provider reset clocks may differ from any "
    "rolling window derived from these records."
)
CONTEXT_REQUIRED_FIELDS = ("input_tokens", "output_tokens", "captured_at")
CONTEXT_LIMITATION = (
    "Caller-supplied context snapshot only. This engine never reads hidden "
    "conversation stores, session databases, or provider requests. Token counts "
    "are not tokenizer output and cannot establish the host's live context."
)


def parse_context_snapshot(data: Any) -> dict[str, Any]:
    """Validate an explicitly supplied context snapshot; no hidden reads."""
    if not isinstance(data, dict):
        raise ValueError("Context snapshot must be a JSON object")
    version = data.get("schema_version")
    if version is not None and version != TELEMETRY_SCHEMA_VERSION:
        raise ValueError(f"Unsupported context snapshot schema_version: {version}")
    for field in CONTEXT_REQUIRED_FIELDS:
        if field not in data:
            raise ValueError(f"Context snapshot is missing required field: {field}")
    for field in FORBIDDEN_FIELD_NAMES:
        if any(str(key).lower() == field for key in data):
            raise ValueError(f"Context snapshot contains a secret-like field: {field}")
    for field in ("input_tokens", "output_tokens"):
        value = data[field]
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise ValueError(f"Context snapshot has an invalid {field}")
    try:
        datetime.fromisoformat(str(data["captured_at"]).replace("Z", "+00:00"))
    except ValueError:
        raise ValueError("Context snapshot has an invalid captured_at") from None
    snapshot = dict(data)
    snapshot["source"] = "host-supplied-snapshot"
    snapshot["limitation"] = CONTEXT_LIMITATION
    return snapshot


def validate_usage_event(raw: Any, index: int = 0) -> dict[str, Any]:
    """Validate one exported event and return a sanitized copy."""
    if not isinstance(raw, dict):
        raise ValueError(f"Usage event #{index} must be a JSON object")
    for field in REQUIRED_EVENT_FIELDS:
        if field not in raw:
            raise ValueError(f"Usage event #{index} is missing required field: {field}")
    for field in FORBIDDEN_FIELD_NAMES:
        if any(str(key).lower() == field for key in raw):
            raise ValueError(f"Usage event #{index} contains a secret-like field and was rejected: {field}")
    if not isinstance(raw["provider"], str) or not raw["provider"].strip():
        raise ValueError(f"Usage event #{index} has an invalid provider")
    if not isinstance(raw["model_id"], str) or not raw["model_id"].strip():
        raise ValueError(f"Usage event #{index} has an invalid model_id")
    for field in ("input_tokens", "output_tokens", "requests"):
        value = raw[field]
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise ValueError(f"Usage event #{index} has an invalid {field}")
    if raw["requests"] == 0:
        raise ValueError(f"Usage event #{index} has zero requests")
    try:
        datetime.fromisoformat(str(raw["recorded_at"]).replace("Z", "+00:00"))
    except ValueError:
        raise ValueError(f"Usage event #{index} has an invalid recorded_at") from None
    event = dict(raw)
    event["recorded_by"] = "host-export-intake"
    return event


def _sanitize_rejected_event(raw: Any) -> Any:
    """Never echo secret-like values back in a rejection report."""
    if not isinstance(raw, dict):
        return raw
    return {
        key: "[redacted]" if str(key).lower() in FORBIDDEN_FIELD_NAMES else value
        for key, value in raw.items()
    }


def parse_host_usage_export(data: Any) -> dict[str, Any]:
    """Validate a host-supplied export payload without touching the filesystem."""
    if not isinstance(data, dict):
        raise ValueError("Usage export must be a JSON object")
    version = data.get("schema_version")
    if version is not None and version != TELEMETRY_SCHEMA_VERSION:
        raise ValueError(f"Unsupported usage export schema_version: {version}")
    events = data.get("events")
    if not isinstance(events, list):
        raise ValueError("Usage export must contain an events list")
    accepted: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []
    for index, raw in enumerate(events, 1):
        try:
            accepted.append(validate_usage_event(raw, index))
        except ValueError as exc:
            rejected.append({"index": index, "reason": str(exc), "event": _sanitize_rejected_event(raw)})
    return {
        "schema_version": TELEMETRY_SCHEMA_VERSION,
        "event_count": len(accepted),
        "rejected_count": len(rejected),
        "events": accepted,
        "rejected": rejected,
        "limitation": LIMITATION,
    }
