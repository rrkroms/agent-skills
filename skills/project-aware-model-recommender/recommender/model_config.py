"""User-preference-driven, review-only model configuration rendering.

The agent supplies its harness, version and optional current config as data.
The user chooses the target scope and model roles. This module renders review
documents only; it never writes active configuration and never executes code.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from .harness import USER_ACTION, harness_recommendation
from .providers import find_provider_route, load_provider_config


PACKAGE_ROOT = Path(__file__).resolve().parent.parent
TARGETS_FILE = PACKAGE_ROOT / "config" / "config-targets.json"
ROLES = frozenset({"primary", "small", "subagent", "reasoning"})


def load_targets() -> dict[str, Any]:
    return json.loads(TARGETS_FILE.read_text(encoding="utf-8"))


def _alias(model_id: str) -> str:
    return re.sub(r"[^a-z0-9-]+", "-", model_id.lower()).strip("-")[-64:]


def validate_model_descriptors(data: Any) -> list[dict[str, Any]]:
    """Validate caller-supplied model selections; fill reviewed provider fields."""
    raw = data.get("models") if isinstance(data, dict) else data
    if not isinstance(raw, list) or not raw:
        raise ValueError("Model configuration requires a non-empty models list")
    providers = load_provider_config()
    validated: list[dict[str, Any]] = []
    for index, item in enumerate(raw, 1):
        if not isinstance(item, dict):
            raise ValueError(f"Model entry #{index} must be a JSON object")
        provider_id = str(item.get("provider") or "").strip()
        model_id = str(item.get("model_id") or "").strip()
        role = str(item.get("role") or "primary").strip()
        if not provider_id or not model_id:
            raise ValueError(f"Model entry #{index} requires provider and model_id")
        if role not in ROLES:
            raise ValueError(f"Model entry #{index} has unsupported role: {role}")
        provider = providers.get(provider_id)
        if not provider:
            raise ValueError(f"Model entry #{index} provider is not in the reviewed registry: {provider_id}")
        alias = str(item.get("alias") or _alias(model_id))
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,63}", alias):
            raise ValueError(f"Model entry #{index} alias must be 1–64 lowercase letters, numbers or hyphens")
        route = find_provider_route(model_id, provider_id) or {}
        context = item.get("context_tokens")
        if not isinstance(context, int) or context <= 0:
            route_context = route.get("context_tokens")
            context = route_context if isinstance(route_context, int) and route_context > 0 else None
        output_limit = item.get("output_tokens")
        if not isinstance(output_limit, int) or output_limit <= 0:
            route_output = route.get("output_tokens")
            output_limit = route_output if isinstance(route_output, int) and route_output > 0 else None
        tool_call = item.get("tool_call")
        if not isinstance(tool_call, bool):
            tool_call = route.get("tool_call") is True
        image_input = item.get("image_input")
        if not isinstance(image_input, bool):
            image_input = route.get("image_input") is True
        validated.append({
            "provider": provider_id,
            "provider_name": provider["name"],
            "model_id": model_id,
            "alias": alias,
            "role": role,
            "name": str(item.get("name") or route.get("model_name") or model_id),
            "key_env": provider["key_env"],
            "base_url": provider["base_url"],
            "package": provider["opencode_package"],
            "api_protocol": provider["protocol"],
            "context_tokens": context,
            "output_tokens": output_limit,
            "tool_call": tool_call,
            "image_input": image_input,
        })
    return validated


def review_supplied_config(supplied: Any, adapter_id: str) -> dict[str, Any]:
    """Treat agent-supplied config as untrusted data and report shape differences."""
    if not isinstance(supplied, dict):
        raise ValueError("Supplied agent config must be a JSON object")
    expected = {"$schema", "model", "providers", "agents"}
    keys = set(supplied)
    warnings: list[str] = []
    if "provider" in keys:
        warnings.append("Supplied config uses legacy 'provider' key; selected adapter expects 'providers'.")
    if "npm" in json.dumps(supplied):
        warnings.append("Supplied config uses legacy 'npm' field; verify against the official schema.")
    if adapter_id.startswith("opencode-v1"):
        warnings.append("Selected adapter is V1; supplied config should be checked against the V1 docs before merge.")
    return {
        "supplied_keys": sorted(keys),
        "unknown_keys": sorted(keys - expected),
        "warnings": warnings,
        "note": "Supplied config was read as data only. No file was modified.",
    }


def _render_opencode_v2(models: list[dict[str, Any]], agent_name: str | None, target: str) -> dict[str, Any]:
    groups: dict[str, list[dict[str, Any]]] = {}
    for model in models:
        groups.setdefault(model["provider"], []).append(model)
    providers_block: dict[str, Any] = {}
    for provider_id, entries in groups.items():
        first = entries[0]
        models_block: dict[str, Any] = {}
        for entry in entries:
            limit: dict[str, int] = {}
            if isinstance(entry["context_tokens"], int) and entry["context_tokens"] > 0:
                limit["context"] = entry["context_tokens"]
            if isinstance(entry["output_tokens"], int) and entry["output_tokens"] > 0:
                limit["output"] = entry["output_tokens"]
            model_entry: dict[str, Any] = {
                "name": entry["name"],
                "modelID": entry["model_id"],
                "capabilities": {
                    "tools": entry["tool_call"],
                    "input": ["text", "image"] if entry["image_input"] else ["text"],
                    "output": ["text"],
                },
            }
            if limit:
                model_entry["limit"] = limit
            models_block[entry["alias"]] = model_entry
        providers_block[provider_id] = {
            "name": first["provider_name"],
            "env": [first["key_env"]],
            "package": first["package"],
            "settings": {"baseURL": first["base_url"]},
            "models": models_block,
        }
    primary = next((m for m in models if m["role"] == "primary"), models[0])
    reference = f"{primary['provider']}/{primary['alias']}"
    fragment: dict[str, Any] = {
        "$schema": "https://opencode.ai/config.json",
        "model": reference,
        "providers": providers_block,
    }
    if target in {"agent-global", "agent-project", "new-agent"}:
        agent_block: dict[str, Any] = {"model": reference}
        if target == "new-agent":
            agent_block["description"] = "Review-only new agent definition; edit prompt and permissions before use."
        fragment["agents"] = {agent_name: agent_block}
    return fragment


def render_model_config(
    harness: str,
    version: str | None,
    target: str,
    agent_name: str | None,
    models_data: Any,
    supplied_config: Any = None,
    official_sources: list[str] | None = None,
) -> dict[str, Any]:
    """Return a review-only configuration document for the user to apply."""
    targets = load_targets()
    target_info = targets["targets"].get(target)
    if not target_info:
        raise ValueError(f"Unsupported config target: {target}")
    if target_info.get("agent_name_required") and not agent_name:
        raise ValueError(f"Target {target} requires --agent-name")
    recommendation = harness_recommendation(harness, version, official_sources)
    adapter = recommendation["selected_adapter"]
    models = validate_model_descriptors(models_data)
    warnings = list(recommendation["warnings"])
    if adapter is None:
        warnings.append("Harness adapter is unverified; the rendered fragment is generic and must be reviewed against official docs.")
    fragments: list[dict[str, Any]] = []
    if adapter and adapter.get("template") == "opencode-v2-review-fragment":
        fragments.append({
            "format": "opencode-v2-review-fragment",
            "content": _render_opencode_v2(models, agent_name, target),
        })
    else:
        warnings.append("No verified native template for this harness/version; use the official sources and model list below.")
        fragments.append({
            "format": "generic-review-fragment",
            "content": {
                "harness": harness,
                "target": target,
                "agent": agent_name,
                "models": [
                    {
                        "role": model["role"],
                        "provider": model["provider"],
                        "model_id": model["model_id"],
                        "name": model["name"],
                        "key_env": model["key_env"],
                        "base_url": model["base_url"],
                        "api_protocol": model["api_protocol"],
                        "context_tokens": model["context_tokens"],
                        "output_tokens": model["output_tokens"],
                        "tool_call": model["tool_call"],
                    }
                    for model in models
                ],
            },
        })
    return {
        "schema_version": 1,
        "status": "review-only",
        "harness": harness,
        "harness_status": recommendation["status"],
        "harness_version": version,
        "selected_adapter": adapter,
        "official_sources": recommendation["official_sources"],
        "target": {"id": target, **target_info},
        "agent_name": agent_name,
        "models": [
            {"role": model["role"], "provider": model["provider"], "model_id": model["model_id"], "alias": model["alias"]}
            for model in models
        ],
        "fragments": fragments,
        "supplied_config_review": review_supplied_config(supplied_config, adapter.get("id", "") if adapter else "") if supplied_config is not None else None,
        "warnings": sorted(set(warnings)),
        "config_owner": "user",
        "agent_must_not_modify_config": True,
        "user_action": USER_ACTION,
    }
