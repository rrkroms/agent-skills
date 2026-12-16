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


def harness_recommendation(
    harness: str,
    version: str | None,
    official_sources: list[str] | None = None,
) -> dict[str, Any]:
    """Select a reviewed adapter, or return an explicit unverified review result.

    The harness ID and version are supplied by the caller. An unknown harness is
    not an error: the skill never hard-limits which harnesses may be described.
    """
    registry = load_harness_registry()
    entry = registry["harnesses"].get(harness)
    supplied_sources = []
    for url in official_sources or []:
        if isinstance(url, str) and url.strip():
            supplied_sources.append({
                "id": f"supplied-{len(supplied_sources) + 1}",
                "url": url.strip(),
                "kind": "caller-supplied-reference",
                "purpose": "Caller-supplied official source; verify before use.",
            })
    warnings: list[str] = []
    if entry is None:
        warnings.append(f"No reviewed adapter entry for harness '{harness}'. Output is unverified; add a registry entry or supply official sources.")
        return {
            "harness": harness,
            "display_name": harness,
            "supplied_version": version,
            "selected_adapter": None,
            "official_sources": supplied_sources,
            "version_request": "Ask the running agent for its harness version and config shape.",
            "config_owner": registry.get("config_owner", "user"),
            "agent_must_not_modify_config": registry.get("agent_must_not_modify_config", True),
            "user_action": USER_ACTION,
            "warnings": warnings,
            "status": "unverified-harness",
        }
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
    sources = list(entry.get("official_sources", [])) + supplied_sources
    return {
        "harness": harness,
        "display_name": entry.get("display_name", harness),
        "supplied_version": version,
        "selected_adapter": adapter,
        "official_sources": sources,
        "version_request": entry.get("version_request", "Ask the running agent for its installed version."),
        "config_owner": registry.get("config_owner", "user"),
        "agent_must_not_modify_config": registry.get("agent_must_not_modify_config", True),
        "user_action": USER_ACTION,
        "warnings": warnings,
        "status": "reviewed-adapter" if adapter else "unknown-version",
    }
