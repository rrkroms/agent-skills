from __future__ import annotations

import json
import re
from typing import Any


def _number(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value if value >= 0 else None
    if isinstance(value, float):
        return int(value) if value >= 0 else None
    if isinstance(value, str):
        raw = value.strip().lower().replace(",", "")
        if raw in {"", "unknown", "not published", "n/a", "varies", "provider-dependent", "-"}:
            return None
        match = re.fullmatch(r"(\d+(?:\.\d+)?)\s*([km]?)", raw)
        if not match:
            return None
        value_num = float(match.group(1))
        multiplier = {"": 1, "k": 1_000, "m": 1_000_000}[match.group(2)]
        return int(value_num * multiplier)
    return None


def _key(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-") or "unknown"


def _base_record(source: dict[str, Any], provider: str, model_name: str, model_id: str | None) -> dict[str, Any]:
    return {
        "source_id": source["id"],
        "source_name": source["name"],
        "source_url": source["url"],
        "source_checked_at": None,
        "provider_name": provider,
        "model_name": model_name,
        "model_id": model_id,
        "canonical_model_key": _key(model_name),
        "route_key": f"{_key(provider)}::{model_id or _key(model_name)}",
        "api_protocol": "unknown",
        "candidate_base_url": None,
        "context_tokens": None,
        "input_tokens": None,
        "output_tokens": None,
        "rpm": None,
        "tpm": None,
        "rpd": None,
        "tpd": None,
        "monthly_requests": None,
        "concurrent_requests": None,
        "free_classification": "unknown",
        "free_evidence_level": "discovery-only",
        "no_card_required": None,
        "tool_call": None,
        "tool_call_scope": "unknown",
        "context_scope": "unknown",
        "image_input": None,
        "pricing_input": None,
        "pricing_output": None,
        "source_claimed_verified_at": None,
        "warnings": [],
    }


def parse_freeinference(data: dict[str, Any], source: dict[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for provider in data.get("providers", []) if isinstance(data, dict) else []:
        if not isinstance(provider, dict):
            continue
        provider_name = str(provider.get("name") or "Unknown provider")
        for model in provider.get("models", []) or []:
            if not isinstance(model, dict):
                continue
            model_name = str(model.get("name") or "Unknown model")
            rec = _base_record(source, provider_name, model_name, None)
            rec.update({
                "candidate_base_url": provider.get("base_url"),
                "context_tokens": _number(model.get("context")),
                "context_scope": "provider-model-metadata",
                "rpm": _number(model.get("rpm")),
                "tpm": _number(model.get("tpm")),
                "rpd": _number(model.get("rpd")),
                "tpd": _number(model.get("tpd")),
                "monthly_requests": None,
                "concurrent_requests": _number(model.get("concurrency")),
                "free_classification": str(provider.get("free_type") or "source-claimed-free").lower(),
                "free_evidence_level": "third-party-source-claim",
                "no_card_required": (not provider.get("card_required")) if isinstance(provider.get("card_required"), bool) else None,
                "provider_status": str(provider.get("status") or "unknown").lower(),
                "source_claimed_verified_at": model.get("verified") or provider.get("verified"),
            })
            method = str(provider.get("verified_method") or "").lower()
            if method == "live-probe":
                rec["free_evidence_level"] = "third-party-live-probe-claim"
            rec["warnings"].append("Directory metadata is not an independent verification by this tool.")
            rows.append(rec)
    return rows


def parse_llmsfree(data: dict[str, Any], source: dict[str, Any]) -> list[dict[str, Any]]:
    """Parse llms.free full snapshot, preserving provider and offer status."""
    rows: list[dict[str, Any]] = []
    if not isinstance(data, dict):
        return rows
    provider_rows = data.get("providers", []) if isinstance(data.get("providers"), list) else []
    model_rows = data.get("models", []) if isinstance(data.get("models"), list) else []
    providers = {p.get("slug"): p for p in provider_rows if isinstance(p, dict) and p.get("slug")}
    models = {m.get("slug"): m for m in model_rows if isinstance(m, dict) and m.get("slug")}
    offers = data.get("offers", []) if isinstance(data.get("offers"), list) else []
    for offer in offers:
        if not isinstance(offer, dict):
            continue
        provider = providers.get(offer.get("providerSlug"), {})
        model = models.get(offer.get("modelSlug"), {})
        provider_name = str(provider.get("name") or offer.get("providerSlug") or "Unknown provider")
        model_id = offer.get("apiModelId")
        model_name = str(model.get("name") or offer.get("modelSlug") or model_id or "Unknown model")
        offer_status = str(offer.get("status") or "unknown").lower()
        provider_status = str(provider.get("status") or "unknown").lower()
        free_type = str(provider.get("freeType") or "unknown").lower()
        rec = _base_record(source, provider_name, model_name, str(model_id) if model_id else None)
        capabilities = model.get("capabilities") if isinstance(model.get("capabilities"), list) else []
        no_card = provider.get("noCardRequired") if isinstance(provider.get("noCardRequired"), bool) else None
        provider_limits = provider.get("limits") if isinstance(provider.get("limits"), dict) else {}
        offer_limits = offer.get("limits") if isinstance(offer.get("limits"), dict) else {}
        offer_verification = offer.get("verification") if isinstance(offer.get("verification"), dict) else {}
        provider_verification = provider.get("verification") if isinstance(provider.get("verification"), dict) else {}
        quota_note = " ".join(str(x) for x in (offer.get("unitNote"), provider_limits.get("unitNote"), provider.get("quotaNote")) if x)
        monthly_match = re.search(r"(\d[\d,]*)\s*(?:api\s*)?(?:calls?|requests?)?\s*(?:/\s*mo(?:nth)?|per\s+month|monthly)", quota_note, re.I)
        tpd_match = re.search(r"(\d[\d,]*\s*[km]?)\s*TPD", quota_note, re.I)
        monthly_requests = _number(monthly_match.group(1)) if monthly_match else None
        tpd_value = _number(offer.get("tpd") or offer_limits.get("tpd") or provider_limits.get("tpd"))
        if tpd_value is None and tpd_match:
            tpd_value = _number(tpd_match.group(1))
        if offer_status != "active":
            evidence = "retired-or-inactive-route"
            classification = "retired"
        elif provider_status == "verified" and no_card is True and free_type in {"free-tier", "free-models", "free-model", "free"}:
            evidence = "third-party-verified-claim"
            classification = "ongoing-free"
        elif "credit" in free_type or "trial" in free_type:
            evidence = "third-party-verified-claim" if provider_status == "verified" else "third-party-source-claim"
            classification = "trial-credits"
        elif provider_status == "verified":
            evidence = "third-party-verified-claim"
            classification = free_type
        else:
            evidence = "third-party-source-claim"
            classification = free_type
        rec.update({
            "candidate_base_url": provider.get("baseUrl"),
            "api_protocol": "openai-chat-completions" if provider.get("openaiCompatible") is True else "unknown",
            "context_tokens": _number(model.get("contextLength")),
            "context_scope": "canonical-model-metadata",
            "rpm": _number(offer.get("rpm") or offer_limits.get("rpm") or provider_limits.get("rpm")),
            "tpm": _number(offer.get("tpm") or offer_limits.get("tpm") or provider_limits.get("tpm")),
            "rpd": _number(offer.get("rpd") or offer_limits.get("rpdNumeric") or provider_limits.get("rpdNumeric")),
            "tpd": tpd_value,
            "monthly_requests": monthly_requests,
            "free_classification": classification,
            "free_evidence_level": evidence,
            "provider_status": provider_status,
            "route_status": offer_status,
            "free_type": free_type,
            "no_card_required": no_card,
            "tool_call": "tools" in capabilities if capabilities else None,
            "tool_call_scope": "canonical-model-metadata" if capabilities else "unknown",
            "image_input": "vision" in capabilities if capabilities else None,
            "source_claimed_verified_at": offer_verification.get("date") or provider_verification.get("date"),
            "warnings": [
                f"Source provider status={provider_status}; route offer status={offer_status}; freeType={free_type}.",
                "Third-party documentation is not independent confirmation of this user's account eligibility or current remaining quota.",
            ],
        })
        if offer_status != "active":
            rec["warnings"].append("This route is marked inactive/ended by the source and must not be recommended as currently available.")
        rows.append(rec)

    # Preserve provider-only entries when no exact model offer was published.
    providers_with_offer = {offer.get("providerSlug") for offer in offers if isinstance(offer, dict)}
    for slug, provider in providers.items():
        if slug in providers_with_offer:
            continue
        example = provider.get("exampleModel")
        if not example:
            continue
        rec = _base_record(source, str(provider.get("name") or slug), str(example), str(example))
        limits = provider.get("limits") if isinstance(provider.get("limits"), dict) else {}
        verification = provider.get("verification") if isinstance(provider.get("verification"), dict) else {}
        quota_note = " ".join(str(x) for x in (limits.get("unitNote"), provider.get("quotaNote")) if x)
        monthly_match = re.search(r"(\d[\d,]*)\s*(?:api\s*)?(?:calls?|requests?)?\s*(?:/\s*mo(?:nth)?|per\s+month|monthly)", quota_note, re.I)
        rec.update({
            "candidate_base_url": provider.get("baseUrl"),
            "api_protocol": "openai-chat-completions" if provider.get("openaiCompatible") is True else "unknown",
            "rpm": _number(limits.get("rpm")),
            "tpm": _number(limits.get("tpm")),
            "rpd": _number(limits.get("rpdNumeric")),
            "tpd": _number(limits.get("tpd")),
            "monthly_requests": _number(monthly_match.group(1)) if monthly_match else None,
            "free_classification": str(provider.get("freeType") or "unknown").lower(),
            "free_evidence_level": "third-party-verified-claim" if provider.get("status") == "verified" else "third-party-source-claim",
            "provider_status": str(provider.get("status") or "unknown").lower(),
            "route_status": "unknown",
            "free_type": str(provider.get("freeType") or "unknown").lower(),
            "no_card_required": provider.get("noCardRequired") if isinstance(provider.get("noCardRequired"), bool) else None,
            "source_claimed_verified_at": verification.get("date"),
            "warnings": ["Provider/example model metadata only; exact model offer was not available in the offers list."],
        })
        rows.append(rec)
    return rows


def parse_openrouter(data: dict[str, Any], source: dict[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for item in data.get("data", []) if isinstance(data, dict) else []:
        if not isinstance(item, dict) or not item.get("id"):
            continue
        model_id = str(item["id"])
        pricing = item.get("pricing") if isinstance(item.get("pricing"), dict) else {}
        architecture = item.get("architecture") if isinstance(item.get("architecture"), dict) else {}
        prompt_price = pricing.get("prompt")
        completion_price = pricing.get("completion")
        zero_price = str(prompt_price) in {"0", "0.0", "0.000000"} and str(completion_price) in {"0", "0.0", "0.000000"}
        explicit_free = model_id.endswith(":free")
        rec = _base_record(source, "OpenRouter", str(item.get("name") or model_id), model_id)
        params = item.get("supported_parameters") or []
        rec.update({
            "api_protocol": "openai-chat-completions",
            "candidate_base_url": "https://openrouter.ai/api/v1",
            "context_tokens": _number(item.get("context_length")),
            "context_scope": "route",
            "output_tokens": _number(item.get("top_provider", {}).get("max_completion_tokens") if isinstance(item.get("top_provider"), dict) else None),
            "tool_call": "tools" in params or "tool_choice" in params if params else None,
            "tool_call_scope": "route" if params else "unknown",
            "image_input": "image" in (architecture.get("input_modalities") or []),
            "pricing_input": prompt_price,
            "pricing_output": completion_price,
            "free_classification": "explicit-free-variant" if explicit_free else ("zero-price-catalogue-entry" if zero_price else "paid-or-unknown"),
            "free_evidence_level": "public-catalogue-only" if (explicit_free or zero_price) else "not-free-eligible",
        })
        if not explicit_free and zero_price:
            rec["warnings"].append("Zero catalogue price is not sufficient to prove a recurring free entitlement.")
        rows.append(rec)
    return rows


def parse_f24(data: dict[str, Any], source: dict[str, Any]) -> list[dict[str, Any]]:
    """Parse F24's OpenAI-style public model index without trusting its URLs."""
    rows: list[dict[str, Any]] = []
    items = data.get("data", []) if isinstance(data, dict) and isinstance(data.get("data"), list) else []
    for item in items:
        if isinstance(item, str):
            # Legacy string entries are names only; no exact route identity is assumed.
            model_id, name = item, item
            provider_name = "F24 SALES route index"
            free_flag = None
            route_status = "unknown"
            candidate_base_url = None
            last_tested = None
            creator = None
        elif isinstance(item, dict):
            model_id = item.get("id") or item.get("name")
            name = item.get("name") or model_id
            provider_name = str(item.get("provider") or "F24 SALES route index")
            free_flag = item.get("free") if isinstance(item.get("free"), bool) else None
            route_status = str(item.get("status") or "unknown").lower()
            candidate_base_url = item.get("base_url") if isinstance(item.get("base_url"), str) else None
            last_tested = item.get("last_tested")
            creator = item.get("owned_by")
        else:
            continue
        if not model_id:
            continue
        rec = _base_record(source, provider_name, str(name), str(model_id))
        exact_route = isinstance(item, dict) and bool(item.get("provider")) and bool(candidate_base_url)
        active = route_status in {"available", "active"}
        if free_flag is True:
            evidence = "third-party-live-unfunded-test-claim" if exact_route and active and last_tested else "third-party-route-index-claim"
            classification = "source-tested-free-route" if active else "listed-free-route-not-current"
        elif free_flag is False:
            evidence = "not-free-eligible"
            classification = "not-free"
        else:
            evidence = "third-party-route-index-claim"
            classification = "unknown"
        rec.update({
            "candidate_base_url": candidate_base_url,
            "free_classification": classification,
            "free_evidence_level": evidence,
            "provider_status": "listed" if exact_route else "unknown",
            "route_status": "active" if active else route_status,
            "no_card_required": True if evidence == "third-party-live-unfunded-test-claim" else None,
            "source_claimed_verified_at": last_tested,
            "model_creator": creator,
            "warnings": [
                "F24's directory reports route tests using unfunded accounts without linked payment methods when a timestamp and exact provider route are supplied.",
                "The source-supplied base_url is untrusted metadata and is never fetched or used for a probe/configuration. Only separately reviewed provider endpoints may be contacted.",
                "Provider API protocol and tool-calling support remain unknown until independently verified.",
            ],
        })
        rows.append(rec)
    return rows


def parse_modelsdev(data: dict[str, Any], source: dict[str, Any]) -> list[dict[str, Any]]:
    """Extract metadata only; zero price is never interpreted as free entitlement."""
    rows: list[dict[str, Any]] = []
    if not isinstance(data, dict):
        return rows
    for provider_id, provider in data.items():
        if not isinstance(provider, dict):
            continue
        provider_name = str(provider.get("name") or provider_id)
        models = provider.get("models") if isinstance(provider.get("models"), dict) else {}
        for model_id, model in models.items():
            if not isinstance(model, dict):
                continue
            limit = model.get("limit") if isinstance(model.get("limit"), dict) else {}
            cost = model.get("cost") if isinstance(model.get("cost"), dict) else {}
            rec = _base_record(source, provider_name, str(model.get("name") or model_id), str(model.get("id") or model_id))
            rec.update({
                "api_protocol": {
                "openai": "openai-chat-completions",
                "openai-compatible": "openai-chat-completions",
                "anthropic": "anthropic-messages",
                "bedrock": "bedrock-converse",
                "vertex": "vertex-ai",
            }.get(str(model.get("api") or "").lower(), str(model.get("api") or "unknown")),
                "context_tokens": _number(limit.get("context")),
                "context_scope": "provider-model-metadata",
                "output_tokens": _number(limit.get("output")),
                "tool_call": model.get("tool_call") if isinstance(model.get("tool_call"), bool) else None,
                "tool_call_scope": "provider-model-metadata" if isinstance(model.get("tool_call"), bool) else "unknown",
                "image_input": bool(model.get("modalities", {}).get("input") and "image" in model.get("modalities", {}).get("input", [])) if isinstance(model.get("modalities"), dict) else None,
                "pricing_input": cost.get("input"),
                "pricing_output": cost.get("output"),
                "free_classification": "metadata-only-not-free-verified",
                "free_evidence_level": "model-metadata-only",
                "warnings": ["Models.dev metadata is not a free-tier or account-entitlement verification source."],
            })
            rows.append(rec)
    return rows


PARSERS = {
    "freeinference": parse_freeinference,
    "llmsfree": parse_llmsfree,
    "openrouter": parse_openrouter,
    "f24": parse_f24,
    "modelsdev": parse_modelsdev,
}


def normalize_source(payload: bytes, source: dict[str, Any]) -> list[dict[str, Any]]:
    data = json.loads(payload.decode("utf-8-sig"))
    parser_name = source.get("parser")
    parser = PARSERS.get(parser_name)
    if parser is None:
        raise ValueError(f"Unsupported parser: {parser_name}")
    return parser(data, source)


_PROVIDER_ALIASES = {
    "nvidia": "nvidia", "nvidia nim": "nvidia", "nvidia build": "nvidia",
    "openrouter": "openrouter",
    "google": "google", "google ai studio": "google", "google ai studio (gemini api)": "google", "google deepmind": "google", "google gemini developer api": "google",
    "groq": "groq", "cerebras": "cerebras", "cerebras inference": "cerebras",
    "sambanova": "sambanova", "sambanova cloud": "sambanova",
    "z.ai": "zai", "z.ai (zhipu glm)": "zai", "zhipu ai": "zai",
    "cohere": "cohere",
}

_EVIDENCE_RANK = {
    "third-party-live-unfunded-test-claim": 7,
    "third-party-live-probe-claim": 6,
    "third-party-verified-claim": 5,
    "third-party-source-claim": 4,
    "public-catalogue-only": 3,
    "model-metadata-only": 2,
    "discovery-only": 1,
    "retired-or-inactive-route": 8,
}


def merge_route_evidence(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Merge only exact provider+exact API model IDs; preserve source evidence."""
    groups: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for row in records:
        model_id = row.get("model_id")
        if not model_id:
            key = (f"unmapped:{row.get('source_id')}:{row.get('provider_name')}", row.get("route_key", ""))
        else:
            provider = str(row.get("provider_name", "")).strip().lower()
            provider_key = _PROVIDER_ALIASES.get(provider, _key(provider))
            key = (provider_key, str(model_id).casefold())
        groups.setdefault(key, []).append(row)

    merged: list[dict[str, Any]] = []
    for (provider_key, model_key), items in groups.items():
        def metadata_score(row: dict[str, Any]) -> int:
            score = 0
            score += 4 if row.get("context_scope") == "route" else 3 if row.get("context_scope") == "provider-model-metadata" else 1 if row.get("context_tokens") else 0
            score += 4 if row.get("tool_call_scope") == "route" else 3 if row.get("tool_call_scope") == "provider-model-metadata" else 1 if row.get("tool_call") is not None else 0
            score += 2 if row.get("api_protocol") != "unknown" else 0
            score += 1 if row.get("model_id") else 0
            return score
        base = dict(max(items, key=metadata_score))
        for field, scope_field, scopes in (
            ("context_tokens", "context_scope", {"route": 4, "provider-model-metadata": 3, "canonical-model-metadata": 1}),
            ("tool_call", "tool_call_scope", {"route": 4, "provider-model-metadata": 3, "canonical-model-metadata": 1}),
        ):
            available = [x for x in items if x.get(field) is not None]
            if available:
                chosen = max(available, key=lambda x: scopes.get(x.get(scope_field), 0))
                base[field] = chosen.get(field)
                base[scope_field] = chosen.get(scope_field)
        for field in ("output_tokens", "rpm", "tpm", "rpd", "tpd", "monthly_requests", "no_card_required", "image_input"):
            available = [x for x in items if x.get(field) is not None]
            if available:
                base[field] = available[0].get(field)
        protocol = next((x.get("api_protocol") for x in items if x.get("api_protocol") not in (None, "unknown")), None)
        if protocol:
            base["api_protocol"] = protocol
        evidence_rows = sorted(items, key=lambda x: _EVIDENCE_RANK.get(str(x.get("free_evidence_level")), 0), reverse=True)
        strongest = evidence_rows[0]
        base["free_evidence_level"] = strongest.get("free_evidence_level", "discovery-only")
        base["free_classification"] = strongest.get("free_classification", "unknown")
        base["free_evidence_source_id"] = strongest.get("source_id")
        for field in ("provider_status", "route_status", "free_type", "model_creator", "candidate_base_url", "tpd", "concurrent_requests"):
            value = next((item.get(field) for item in evidence_rows if item.get(field) not in (None, "", "unknown")), None)
            if value is not None:
                base[field] = value
        base["source_claimed_verified_at"] = strongest.get("source_claimed_verified_at")
        base["evidence_sources"] = [
            {"source_id": x.get("source_id"), "source_name": x.get("source_name"), "source_url": x.get("source_url"),
             "evidence_level": x.get("free_evidence_level"), "free_classification": x.get("free_classification"),
             "provider_status": x.get("provider_status"), "route_status": x.get("route_status"),
             "candidate_base_url": x.get("candidate_base_url"), "no_card_required": x.get("no_card_required"),
             "checked_at": x.get("source_checked_at"), "claimed_verified_at": x.get("source_claimed_verified_at")}
            for x in items
        ]
        active = [x for x in items if str(x.get("free_classification", "")).lower() not in {"retired", "paid-only"} and x.get("free_evidence_level") != "retired-or-inactive-route"]
        inactive = [x for x in items if x not in active and x.get("free_evidence_level") == "retired-or-inactive-route"]
        if inactive and active:
            base["free_status_conflict"] = True
            base["warnings"] = list(base.get("warnings", [])) + ["Sources disagree: at least one source marks this exact provider/model route inactive while another reports a free/active state. Manual review required."]
        base["provider_key"] = provider_key
        base["route_key"] = f"{provider_key}::{model_key}"
        all_warnings = [warning for item in items for warning in item.get("warnings", [])]
        base["warnings"] = sorted(set(list(base.get("warnings", [])) + all_warnings))
        merged.append(base)
    return merged
