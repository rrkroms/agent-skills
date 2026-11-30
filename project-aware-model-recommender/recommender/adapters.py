"""Review-only configuration fragments for OpenClaude and Claude Code.

These helpers never write active configuration files, install API keys, or
claim host-native compatibility. They reuse the same strict evidence gates as
the OpenCode fragment generator. The installed host version's schema must be
audited before any fragment is manually merged.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from .providers import find_provider_route, load_provider_config
from .ranking import _strict_free_claim


PACKAGE_ROOT = Path(__file__).resolve().parent.parent
AGENT_CONFIG = PACKAGE_ROOT / "config" / "agent-compatibility.json"
SUPPORTED_AGENTS = frozenset({"openclaude", "claude-code"})


def load_agent_compatibility() -> dict[str, Any]:
    return json.loads(AGENT_CONFIG.read_text(encoding="utf-8"))


def render_agent_fragment(agent: str, provider_id: str, model_id: str, alias: str | None = None) -> dict[str, Any]:
    """Return a review-only fragment; raise ValueError when evidence is insufficient."""
    if agent not in SUPPORTED_AGENTS:
        raise ValueError(f"Unsupported agent adapter: {agent}")
    compat = load_agent_compatibility()["agents"].get(agent)
    if not compat:
        raise ValueError(f"No compatibility record for agent: {agent}")
    provider = load_provider_config().get(provider_id)
    if not provider:
        raise ValueError("Provider is not in the reviewed provider allowlist")
    route = find_provider_route(model_id, provider_id)
    if route is None:
        raise ValueError("Exact model/provider pair not found in the catalogue")
    if not _strict_free_claim(route):
        raise ValueError("Free-access evidence is insufficient for configuration generation")
    protocol = route.get("api_protocol")
    if protocol not in compat.get("supported_protocols", []):
        raise ValueError(f"{agent} does not support the route protocol: {protocol}")
    if provider.get("protocol") != protocol:
        raise ValueError("The route protocol conflicts with the reviewed provider protocol")
    candidate_base_url = route.get("candidate_base_url")
    if candidate_base_url and str(candidate_base_url).rstrip("/") != str(provider["base_url"]).rstrip("/"):
        raise ValueError("Source route endpoint differs from the separately reviewed provider endpoint")
    context = route.get("context_tokens")
    if not isinstance(context, int) or context <= 0 or route.get("context_scope") not in {"route", "provider-model-metadata"}:
        raise ValueError("Refusing to invent a context limit; exact route context metadata is required")
    if route.get("tool_call") is not True or route.get("tool_call_scope") not in {"route", "provider-model-metadata"}:
        raise ValueError("Tool calling is not positively verified for this provider/model route")
    alias = alias or re.sub(r"[^a-z0-9-]+", "-", model_id.lower()).strip("-")[-64:]
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,63}", alias):
        raise ValueError("Alias must be 1–64 lowercase letters, numbers or hyphens")

    warnings = [
        "Review-only fragment. No host configuration was modified.",
        compat.get("notes", "Verify the installed host version's configuration schema before merging."),
        "Host-native tool calling, streaming and multimodal behaviour is not proven by this fragment.",
    ]
    return {
        "agent": agent,
        "agent_display_name": compat.get("display_name", agent),
        "status": "review-only",
        "configuration_target": compat.get("configuration", "host configuration (review manually)"),
        "provider": {
            "id": provider_id,
            "name": provider["name"],
            "base_url": provider["base_url"],
            "key_env": provider["key_env"],
            "protocol": protocol,
        },
        "model": {
            "alias": alias,
            "model_id": model_id,
            "name": route.get("model_name") or model_id,
            "context_tokens": context,
            "tool_call": True,
        },
        "warnings": warnings,
    }
