from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any


STRICT_FREE_EVIDENCE = {
    "third-party-live-unfunded-test-claim",
    "third-party-verified-claim",
}
CLAIM_FREE_EVIDENCE = STRICT_FREE_EVIDENCE | {
    "third-party-live-probe-claim",
    "third-party-source-claim",
    "third-party-route-index-claim",
    "public-catalogue-only",
}


def _fresh_evidence_record(record: dict[str, Any]) -> bool:
    raw = record.get("claimed_verified_at") or record.get("source_claimed_verified_at")
    if not isinstance(raw, str) or not raw.strip():
        return False
    try:
        checked = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return False
    if checked.tzinfo is None:
        checked = checked.replace(tzinfo=timezone.utc)
    age = datetime.now(timezone.utc) - checked.astimezone(timezone.utc)
    if age < timedelta(minutes=-5):
        return False
    source_id = record.get("source_id") or record.get("free_evidence_source_id")
    max_age = timedelta(hours=36) if source_id == "f24-sales" else timedelta(days=14)
    return age <= max_age


def _fresh_evidence(route: dict[str, Any]) -> bool:
    return _fresh_evidence_record({
        "source_id": route.get("free_evidence_source_id") or route.get("source_id"),
        "claimed_verified_at": route.get("source_claimed_verified_at"),
    })


def _strict_free_claim(route: dict[str, Any]) -> bool:
    if route.get("stale") is True or route.get("free_status_conflict") is True:
        return False
    records = route.get("evidence_sources")
    if not isinstance(records, list) or not records:
        records = [{
            "source_id": route.get("free_evidence_source_id") or route.get("source_id"),
            "evidence_level": route.get("free_evidence_level"),
            "free_classification": route.get("free_classification"),
            "provider_status": route.get("provider_status"),
            "route_status": route.get("route_status"),
            "candidate_base_url": route.get("candidate_base_url"),
            "claimed_verified_at": route.get("source_claimed_verified_at"),
        }]
    for evidence in records:
        if not isinstance(evidence, dict) or not _fresh_evidence_record(evidence):
            continue
        level = evidence.get("evidence_level")
        classification = str(evidence.get("free_classification") or "").lower()
        if level == "third-party-live-unfunded-test-claim":
            if (
                evidence.get("route_status") in {"active", "available"}
                and bool(route.get("provider_key"))
                and bool(evidence.get("candidate_base_url"))
                and bool(route.get("model_id"))
                and classification == "source-tested-free-route"
            ):
                return True
        elif level == "third-party-verified-claim":
            if (
                evidence.get("provider_status") == "verified"
                and evidence.get("route_status") == "active"
                and classification in {"ongoing-free", "free-tier", "free-models", "free-model", "free", "trial-credits", "promotional", "promo-free"}
            ):
                return True
    return False


def _agent_protocols(agent: str) -> set[str]:
    if agent == "claude-code":
        return {"anthropic-messages", "bedrock-converse", "vertex-ai"}
    if agent in {"opencode", "openclaude"}:
        return {"openai-chat-completions", "anthropic-messages", "provider-native"}
    return set()


def rank_routes(
    routes: list[dict[str, Any]],
    project: dict[str, Any],
    *,
    agent: str,
    free_evidence: str = "strict",
    require_tools: bool = True,
    require_protocol: bool = True,
) -> list[dict[str, Any]]:
    """Transparent compatibility/evidence screen, never a coding benchmark."""
    project_tokens = max(0, int(project.get("approx_tokens_from_bytes") or 0))
    ranked: list[dict[str, Any]] = []
    protocols = _agent_protocols(agent)
    accepted = STRICT_FREE_EVIDENCE if free_evidence == "strict" else CLAIM_FREE_EVIDENCE
    for route in routes:
        if route.get("stale") is True:
            continue
        protocol = str(route.get("api_protocol") or "unknown")
        evidence_level = str(route.get("free_evidence_level") or "discovery-only")
        if evidence_level not in accepted or route.get("free_status_conflict") is True:
            continue
        if free_evidence == "strict" and not _strict_free_claim(route):
            continue
        if agent == "claude-code" and protocol not in protocols:
            continue
        if require_protocol and agent != "claude-code" and protocol not in protocols:
            continue
        tool_verified = route.get("tool_call") is True and route.get("tool_call_scope") in {"route", "provider-model-metadata"}
        if route.get("tool_call") is False:
            continue
        if require_tools and not tool_verified:
            continue
        warnings = list(route.get("warnings") or [])
        score = 0
        evidence_dimensions = 0
        if evidence_level == "third-party-live-unfunded-test-claim":
            score += 30
            evidence_dimensions += 1
        elif evidence_level == "third-party-live-probe-claim":
            score += 25
            evidence_dimensions += 1
        elif evidence_level == "third-party-verified-claim":
            if route.get("free_classification") in {"trial-credits", "promotional", "promo-free"}:
                score += 8
                warnings.append("This is time-limited promotional or trial access, not an ongoing free tier.")
            else:
                score += 22 if route.get("no_card_required") is True else 18
            evidence_dimensions += 1
        else:
            score += 12
            evidence_dimensions += 1
        if protocol in protocols and protocol != "unknown":
            score += 20
            evidence_dimensions += 1
        elif protocol == "unknown":
            warnings.append(f"API protocol is unknown; compatibility with {agent} has not been verified.")
        if route.get("tool_call") is True and route.get("tool_call_scope") in {"route", "provider-model-metadata"}:
            score += 20
            evidence_dimensions += 1
        elif route.get("tool_call") is True:
            warnings.append("Model-family metadata suggests tool support, but provider-route tool support is not confirmed.")
        elif route.get("tool_call") is None:
            warnings.append("Tool/function calling is unknown; do not assume agent-tool compatibility.")
        context = route.get("context_tokens")
        context_fit = "unknown"
        if isinstance(context, int) and context > 0 and route.get("context_scope") in {"route", "provider-model-metadata"}:
            estimated_need = max(8192, int(project_tokens * 1.25))
            context_fit = "fits-estimate" if context >= estimated_need else "below-estimate"
            if context_fit == "fits-estimate":
                score += 15
                evidence_dimensions += 1
            else:
                warnings.append("Advertised context is below the rough project byte/token estimate; use a smaller task context or another model.")
        elif isinstance(context, int) and context > 0:
            warnings.append("Only canonical model context is known; provider/free-route context is not confirmed.")
        else:
            warnings.append("Context capacity is unknown.")
        if route.get("no_card_required") is True:
            score += 10
            evidence_dimensions += 1
        elif route.get("no_card_required") is None:
            warnings.append("Payment-card requirement is unknown.")
        if route.get("source_checked_at"):
            score += 5
            evidence_dimensions += 1
        result = dict(route)
        result.update({
            "fit_score": score,
            "evidence_dimensions": evidence_dimensions,
            "context_fit": context_fit,
            "project_estimated_tokens": project_tokens,
            "recommendation_status": "provisional",
            "warnings": sorted(set(warnings)),
            "score_disclaimer": "Compatibility/evidence screening score only. Not an independent coding benchmark, measured provider ranking, or proof of the user's free account entitlement.",
        })
        ranked.append(result)
    ranked.sort(key=lambda row: (row["fit_score"], row["evidence_dimensions"], row.get("source_checked_at") or ""), reverse=True)
    return ranked
