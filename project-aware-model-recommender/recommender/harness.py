"""Version-aware harness adapter selection.

The caller supplies the harness ID and its currently installed version. This
module never executes shell commands, never fetches documentation, and never
writes or edits active agent configuration. Its output is a recommendation for
the human user; the host agent must not modify its own config.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any


PACKAGE_ROOT = Path(__file__).resolve().parent.parent
REGISTRY_FILE = PACKAGE_ROOT / "config" / "harness-adapters.json"
USER_ACTION = (
    "The host agent must not modify its own configuration. Review the official "
    "sources and the selected adapter, then apply any change manually after "
    "backup and approval."
)


def load_harness_registry() -> dict[str, Any]:
    return json.loads(REGISTRY_FILE.read_text(encoding="utf-8"))


def _version_tuple(raw: str) -> tuple[int, ...]:
    parts = re.findall(r"\d+", str(raw))
    if not parts:
        raise ValueError(f"Invalid version: {raw}")
    return tuple(int(part) for part in parts[:3])


def _matches_range(version: str, range_text: str) -> bool:
    current = _version_tuple(version)
    for clause in str(range_text).split(","):
        clause = clause.strip()
        match = re.fullmatch(r"(>=|<=|>|<|=)?\s*([\d.]+)", clause)
        if not match:
            return False
        operator, number = match.group(1) or "=", match.group(2)
        target = _version_tuple(number)
        if operator == ">=" and not current >= target:
            return False
        if operator == "<=" and not current <= target:
            return False
        if operator == ">" and not current > target:
            return False
        if operator == "<" and not current < target:
            return False
        if operator == "=" and current[:len(target)] != target:
            return False
    return True


def harness_recommendation(harness: str, version: str | None) -> dict[str, Any]:
    """Select the reviewed adapter pattern for the caller-supplied version."""
    registry = load_harness_registry()
    entry = registry["harnesses"].get(harness)
    if not entry:
        raise ValueError(f"Unknown harness: {harness}")
    warnings: list[str] = []
    adapter = None
    if not version:
        warnings.append("No harness version supplied; no adapter pattern can be selected.")
    else:
        for candidate in entry.get("adapters", []):
            if _matches_range(version, candidate.get("version_range", "")):
                adapter = dict(candidate)
                break
        if adapter is None:
            warnings.append(f"No reviewed adapter covers harness version {version}; consult the official sources manually.")
    return {
        "harness": harness,
        "display_name": entry.get("display_name", harness),
        "supplied_version": version,
        "selected_adapter": adapter,
        "official_sources": list(entry.get("official_sources", [])),
        "version_request": entry.get("version_request", "Ask the running agent for its installed version."),
        "config_owner": registry.get("config_owner", "user"),
        "agent_must_not_modify_config": registry.get("agent_must_not_modify_config", True),
        "user_action": USER_ACTION,
        "warnings": warnings,
    }
