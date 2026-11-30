from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .security import SafeFetcher

PACKAGE_ROOT = Path(__file__).resolve().parent.parent
PROVIDER_FILE = PACKAGE_ROOT / "config" / "providers.json"
CACHE_DIR = Path(os.environ.get("LOCALAPPDATA", Path.home() / ".cache")) / "ProjectAwareModelRecommender"


def load_provider_config() -> dict[str, Any]:
    return json.loads(PROVIDER_FILE.read_text(encoding="utf-8"))["providers"]


def load_catalog() -> dict[str, Any]:
    path = CACHE_DIR / "catalog.json"
    if not path.exists():
        raise FileNotFoundError("No catalogue cache. Run: python -m recommender refresh")
    return json.loads(path.read_text(encoding="utf-8"))


def save_probe_result(result: dict[str, Any]) -> None:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    path = CACHE_DIR / "probe-results.json"
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"schema_version": 1, "probes": []}
    data["probes"].append(result)
    data["probes"] = data["probes"][-500:]
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(data, indent=2), encoding="utf-8")
    temp.replace(path)


def _safe_model_id(value: str) -> bool:
    return bool(value) and len(value) <= 240 and re.fullmatch(r"[A-Za-z0-9._:/@+-]+", value) is not None


def model_appears_in_catalog(model_id: str) -> bool:
    catalog = load_catalog()
    return any(route.get("model_id") == model_id for route in catalog.get("routes", []))


def find_provider_route(model_id: str, provider_id: str) -> dict[str, Any] | None:
    provider = load_provider_config().get(provider_id)
    if not provider:
        return None
    aliases = {str(x).casefold() for x in provider.get("source_name_aliases", [])}
    candidates = [r for r in load_catalog().get("routes", [])
                  if r.get("model_id") == model_id and (str(r.get("provider_name", "")).casefold() in aliases or r.get("provider_key") == provider_id)]
    return max(candidates, key=lambda r: (r.get("context_scope") in {"route", "provider-model-metadata"},
                                          r.get("tool_call_scope") in {"route", "provider-model-metadata"},
                                          r.get("free_evidence_level") == "third-party-live-unfunded-test-claim",
                                          r.get("source_checked_at") or ""), default=None)


def probe_openai_route(provider_id: str, model_id: str, *, confirm_request: bool = False) -> dict[str, Any]:
    if not _safe_model_id(model_id):
        raise ValueError("Model ID contains unsupported characters")
    provider = load_provider_config().get(provider_id)
    if not provider:
        raise ValueError("Provider is not in the reviewed provider allowlist")
    route = find_provider_route(model_id, provider_id)
    if route is None:
        raise ValueError("Exact model/provider pair was not found in the refreshed catalogue; refusing arbitrary route probing")
    from .ranking import _strict_free_claim
    if not _strict_free_claim(route):
        raise ValueError("Probe blocked: the exact provider/model route lacks fresh strict free-access evidence")
    if not confirm_request:
        raise ValueError("Probe not sent. Re-run with --confirm-request after reviewing that the call may consume free quota or trial allowance and may be billable if provider account terms differ.")
    key = os.environ.get(provider["key_env"], "")
    if not key:
        raise ValueError(f"Set the {provider['key_env']} environment variable; the tool will not read .env or save credentials")
    payload = {
        "model": model_id,
        "messages": [{"role": "user", "content": "Reply with exactly ROUTE_OK"}],
        "max_tokens": 16,
        "stream": False,
    }
    fetcher = SafeFetcher(timeout=20)
    result = fetcher.post_json(provider["chat_completions_url"], payload, api_key=key)
    data = json.loads(result.body.decode("utf-8-sig"))
    content = None
    try:
        content = data["choices"][0]["message"].get("content")
    except (KeyError, IndexError, TypeError):
        pass
    output_text = content if isinstance(content, str) else ""
    passed = output_text.strip() == "ROUTE_OK"
    report = {
        "provider_id": provider_id,
        "provider_name": provider["name"],
        "model_id": model_id,
        "probe_type": "minimal-chat-completions",
        "status": "passed" if passed else "response-unconfirmed",
        "http_status": result.status,
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "response_marker_found": passed,
        "free_entitlement_verified": False,
        "note": "This probe proves only that this credential can reach the endpoint and obtain a completion. It does not prove a free tier, no-card status, or remaining quota.",
    }
    save_probe_result(report)
    # Do not output raw content or any credential material.
    return report


def provider_key_guide(provider_id: str) -> dict[str, Any]:
    """Return reviewed key/set-up guidance; never fetch links or create accounts."""
    provider = load_provider_config().get(provider_id)
    if not provider:
        raise ValueError("Provider is not in the reviewed provider allowlist")
    return {
        "provider_id": provider_id,
        "name": provider["name"],
        "key_env": provider["key_env"],
        "base_url": provider["base_url"],
        "protocol": provider.get("protocol"),
        "docs": provider.get("docs"),
        "key_docs": provider.get("key_docs"),
        "steps": [
            "Open the official key/account link below and sign in; create an account only if you choose to.",
            "Create an API key and set a spending limit if the provider offers one.",
            f"Set the key in the {provider['key_env']} environment variable of the process that runs this skill.",
            "Never place the key in CLI arguments, config files, source files, logs or chat messages.",
        ],
        "note": "Links are checked-in references for human review. The skill does not fetch them, create accounts, or store credentials.",
    }


def render_opencode_fragment(provider_id: str, model_id: str, alias: str | None = None) -> dict[str, Any]:
    provider = load_provider_config().get(provider_id)
    if not provider:
        raise ValueError("Provider is not in the reviewed provider allowlist")
    route = find_provider_route(model_id, provider_id)
    if route is None:
        raise ValueError("Exact model/provider pair not found in the catalogue")
    from .ranking import _strict_free_claim
    if not _strict_free_claim(route):
        raise ValueError("Free-access evidence is insufficient for configuration generation. Strict mode requires a fresh active, source-verified offer or an exact live-unfunded provider route.")
    if provider["protocol"] != "openai-chat-completions":
        raise ValueError("V1 OpenCode fragment generator supports only approved OpenAI Chat Completions routes")
    route_protocol = route.get("api_protocol")
    if route_protocol != provider["protocol"]:
        raise ValueError("The route API protocol is unknown or conflicts with the reviewed provider protocol")
    candidate_base_url = route.get("candidate_base_url")
    if candidate_base_url and str(candidate_base_url).rstrip("/") != str(provider["base_url"]).rstrip("/"):
        raise ValueError("The source route endpoint differs from the separately reviewed provider endpoint")
    alias = alias or re.sub(r"[^a-z0-9-]+", "-", model_id.lower()).strip("-")[-64:]
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,63}", alias):
        raise ValueError("Alias must be 1–64 lowercase letters, numbers or hyphens")
    context = route.get("context_tokens")
    output = route.get("output_tokens")
    if not isinstance(context, int) or context <= 0:
        raise ValueError("Refusing to invent a context limit; verify the exact route's context metadata first")
    capabilities = {
        "tools": route.get("tool_call") is True,
        "input": ["text", "image"] if route.get("image_input") is True else ["text"],
        "output": ["text"],
    }
    if route.get("tool_call") is not True or route.get("tool_call_scope") not in {"route", "provider-model-metadata"}:
        raise ValueError("Tool calling is not positively verified for this provider/model route; refusing to enable this agent model")
    if route.get("context_scope") not in {"route", "provider-model-metadata"}:
        raise ValueError("Context value is only canonical-model metadata, not provider/model route metadata; refusing to set an OpenCode context limit")
    model_entry: dict[str, Any] = {
        "name": route.get("model_name") or model_id,
        "modelID": model_id,
        "capabilities": capabilities,
        "limit": {"context": context},
    }
    input_limit = route.get("input_tokens")
    if isinstance(input_limit, int) and input_limit > 0:
        model_entry["limit"]["input"] = input_limit
    if isinstance(output, int) and output > 0:
        model_entry["limit"]["output"] = output
    fragment = {
        "$schema": "https://opencode.ai/config.json",
        "model": f"{provider_id}/{alias}",
        "providers": {
            provider_id: {
                "name": provider["name"],
                "env": [provider["key_env"]],
                "package": provider["opencode_package"],
                "settings": {
                    "baseURL": provider["base_url"],
                },
                "models": {alias: model_entry},
            }
        },
    }
    return fragment
