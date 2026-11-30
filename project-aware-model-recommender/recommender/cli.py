from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import __version__
from .project import inspect_project
from .benchmark import ingest_benchmarks
from .adapters import render_agent_fragment
from .harness import harness_recommendation
from .model_config import load_targets, render_model_config
from .quality import score_quality
from .router import build_failover_plan
from .telemetry import parse_context_snapshot, parse_host_usage_export
from .providers import CACHE_DIR, load_catalog, probe_openai_route, provider_key_guide, render_opencode_fragment
from .ranking import rank_routes
from .sources import collect_sources, load_sources
from .normalize import merge_route_evidence
from .usage import quota_assessment, record_imported_event, record_usage, usage_summary


def _write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    temp.replace(path)


def _print_sources() -> None:
    for source in load_sources():
        kind = source.get("kind", "unknown")
        print(f"{source['id']:<31} {kind:<22} {source['name']}")
        print(f"  {source['url']}")


def command_refresh(args: argparse.Namespace) -> int:
    ids = args.source if args.source else None
    fresh = collect_sources(ids)
    cache_path = CACHE_DIR / "catalog.json"
    old = None
    if cache_path.exists():
        try:
            old = json.loads(cache_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            old = None
    successful = {row["source_id"] for row in fresh["sources"] if row["status"] == "success"}
    failed = {row["source_id"] for row in fresh["sources"] if row["status"] == "failed"}
    not_requested = {row["source_id"] for row in fresh["sources"] if row["status"] == "not-requested"}
    retained = []
    if old:
        for route in old.get("routes", []):
            sid = route.get("source_id")
            if sid in failed or sid in not_requested:
                stale_route = dict(route)
                stale_route["stale"] = True
                stale_route["stale_reason"] = "Source failed or was not selected during the latest refresh; retaining prior evidence without updating its timestamp."
                retained.append(stale_route)
    routes = merge_route_evidence(list(fresh.get("routes", [])) + retained)
    # Preserve old success timestamps for sources that were not fetched this time.
    old_source_rows = {row.get("source_id"): row for row in (old or {}).get("sources", [])}
    merged_source_rows = []
    for row in fresh["sources"]:
        if row["status"] == "not-requested" and row["source_id"] in old_source_rows:
            previous = dict(old_source_rows[row["source_id"]])
            previous["status"] = "not-requested-retained"
            merged_source_rows.append(previous)
        elif row["status"] == "failed" and row["source_id"] in old_source_rows:
            previous = dict(old_source_rows[row["source_id"]])
            previous["status"] = "failed-stale-cache-retained"
            previous["last_refresh_error"] = row.get("detail") or row.get("error_type")
            merged_source_rows.append(previous)
        else:
            merged_source_rows.append(row)
    data = {
        "schema_version": 1,
        "generated_at": fresh["generated_at"],
        "record_count": len(routes),
        "raw_record_count": fresh.get("raw_record_count", len(fresh.get("routes", []))),
        "sources": merged_source_rows,
        "routes": routes,
        "disclaimer": fresh.get("disclaimer"),
        "stale_route_count": sum(1 for route in routes if route.get("stale")),
    }
    if not successful and old:
        print("No source refresh succeeded. Previous catalogue retained but all affected routes are marked stale.", file=sys.stderr)
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        _write_json(cache_path, data)
        return 2
    if not successful and not old:
        print("No source refresh succeeded; no catalogue cache was created.", file=sys.stderr)
        return 2
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    _write_json(cache_path, data)
    print(f"Catalogue refreshed: {data['record_count']} merged routes ({data['stale_route_count']} stale retained)")
    print(f"Cache: {cache_path}")
    for row in merged_source_rows:
        detail = row.get("records", row.get("detail", row.get("last_refresh_error", row.get("error_type", ""))))
        print(f"[{row['status']}] {row['source_id']}: {detail}")
    if failed:
        print("Some sources failed. Their prior records are retained as stale and must not be presented as current.", file=sys.stderr)
    return 0 if successful else 2


def command_profile(args: argparse.Namespace) -> int:
    result = inspect_project(args.project)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    if args.out:
        _write_json(Path(args.out).expanduser(), result)
        print(f"\nWrote profile: {Path(args.out).expanduser()}")
    return 0


def command_recommend(args: argparse.Namespace) -> int:
    catalog = load_catalog()
    profile = inspect_project(args.project)
    agent = args.agent
    if agent == "auto":
        detected = profile["agent_markers"].get("detected")
        if not detected:
            raise ValueError("Agent is not unambiguously detectable from project markers. Supply --agent opencode, openclaude, or claude-code.")
        agent = detected
        print(f"Agent marker detected: {agent} (project-marker-only; active runtime not proven).")
    ranked = rank_routes(
        catalog.get("routes", []), profile,
        agent=agent,
        free_evidence=args.free_evidence,
        require_tools=not args.allow_unknown_tools,
        require_protocol=not args.allow_unknown_protocol,
    )
    quality_note = None
    if args.quality_file:
        quality_path = Path(args.quality_file).expanduser().resolve()
        quality_data = json.loads(quality_path.read_text(encoding="utf-8"))
        ingested = ingest_benchmarks(quality_data)
        scored = score_quality(ingested["records"])
        by_model: dict[str, dict[str, Any]] = {}
        for row in scored["results"]:
            previous = by_model.get(row["model_id"])
            if previous is None or row["quality_score"] > previous["quality_score"]:
                by_model[row["model_id"]] = row
        for item in ranked:
            match = by_model.get(str(item.get("model_id")))
            item["quality_score"] = match["quality_score"] if match else "unknown"
            item["quality_coverage_percent"] = match["coverage_percent"] if match else 0
            item["quality_model_revision"] = match["model_revision"] if match else None
        ranked.sort(key=lambda row: (
            row["quality_score"] if isinstance(row["quality_score"], (int, float)) else -1,
            row["fit_score"],
        ), reverse=True)
        quality_note = (
            f"Quality data: {scored['model_count']} scored model(s); "
            f"{ingested['rejected_count']} benchmark record(s) rejected."
        )
    print(f"Project: {profile['project_root']}")
    print(f"Agent target: {agent}")
    print(f"Approximate bytes/4 token estimate: {profile['approx_tokens_from_bytes']:,}")
    print("\nRanked provisional candidates (evidence/compatibility score; not a benchmark score):")
    if not ranked:
        print("No candidates satisfy the selected evidence policy.")
        print("Try --free-evidence claims to include third-party directory and public-catalogue claims, or refresh sources.")
        return 1
    for index, item in enumerate(ranked[:args.top], 1):
        print(f"\n{index}. model={json.dumps(str(item['model_name']), ensure_ascii=True)} provider={json.dumps(str(item['provider_name']), ensure_ascii=True)}")
        print(f"   Model ID: {json.dumps(str(item.get('model_id') or 'not supplied by source'), ensure_ascii=True)}")
        print(f"   Fit/evidence score: {item['fit_score']}/100; evidence dimensions: {item['evidence_dimensions']}/6")
        if "quality_score" in item:
            print(f"   Quality score: {item['quality_score']}/100 (coverage {item['quality_coverage_percent']}%; revision {item.get('quality_model_revision') or 'unknown'})")
        print(f"   Free classification: {item['free_classification']} ({item['free_evidence_level']})")
        print(f"   Context: {item.get('context_tokens') or 'unknown'}; context fit: {item['context_fit']}")
        print(f"   Tool calling: {item.get('tool_call') if item.get('tool_call') is not None else 'unknown'}; API protocol: {item.get('api_protocol')}")
        print(f"   Limits: RPM={item.get('rpm') or 'unknown'} TPM={item.get('tpm') or 'unknown'} RPD={item.get('rpd') or 'unknown'} TPD={item.get('tpd') or 'unknown'} Monthly requests={item.get('monthly_requests') or 'unknown'}")
        for warning in item.get("warnings", [])[:4]:
            print(f"   WARNING: {json.dumps(str(warning), ensure_ascii=True)}")
    if quality_note:
        print(f"\n{quality_note}")
    print("\nLimits: no external coding benchmark is executed by this command; unknown data remains unknown.")
    print("Quality and fit scores are separate dimensions; neither proves free entitlement.")
    if args.out:
        _write_json(Path(args.out).expanduser(), {"project": profile, "agent": agent, "recommendations": ranked})
    return 0


def command_probe(args: argparse.Namespace) -> int:
    result = probe_openai_route(args.provider, args.model_id, confirm_request=args.confirm_request)
    print(json.dumps(result, indent=2))
    if result["status"] != "passed":
        return 2
    print("\nProbe passed. This does NOT prove free entitlement, no-card eligibility, or remaining quota.")
    return 0


def command_render_opencode(args: argparse.Namespace) -> int:
    fragment = render_opencode_fragment(args.provider, args.model_id, args.alias)
    # A working inference probe is required before a config fragment can be emitted.
    probe_file = CACHE_DIR / "probe-results.json"
    probes = json.loads(probe_file.read_text(encoding="utf-8")) if probe_file.exists() else {"probes": []}
    from datetime import timedelta
    now = datetime.now(timezone.utc)
    passed = False
    for probe in probes.get("probes", []):
        if probe.get("provider_id") != args.provider or probe.get("model_id") != args.model_id or probe.get("status") != "passed":
            continue
        try:
            checked = datetime.fromisoformat(str(probe.get("checked_at")).replace("Z", "+00:00"))
        except ValueError:
            continue
        if checked.tzinfo is None:
            checked = checked.replace(tzinfo=timezone.utc)
        age = now - checked.astimezone(timezone.utc)
        if timedelta(minutes=-5) <= age <= timedelta(minutes=30):
            passed = True
            break
    if not passed:
        raise ValueError("No successful probe exists for this exact provider/model pair within the last 30 minutes. Run a new confirmed probe first.")
    output = Path(args.out).expanduser().resolve()
    # Guard against accidentally overwriting OpenCode's live config.
    if output.name.lower() in {"opencode.json", "opencode.jsonc"}:
        raise ValueError("Output must be a separate review file, not the active OpenCode configuration")
    _write_json(output, fragment)
    print(f"Review-only OpenCode config fragment written to: {output}")
    print("No active agent configuration was modified. Merge manually after review and backup.")
    return 0


def command_render_agent(args: argparse.Namespace) -> int:
    from datetime import timedelta
    fragment = render_agent_fragment(args.agent, args.provider, args.model_id, args.alias)
    probe_file = CACHE_DIR / "probe-results.json"
    probes = json.loads(probe_file.read_text(encoding="utf-8")) if probe_file.exists() else {"probes": []}
    now = datetime.now(timezone.utc)
    passed = False
    for probe in probes.get("probes", []):
        if probe.get("provider_id") != args.provider or probe.get("model_id") != args.model_id or probe.get("status") != "passed":
            continue
        try:
            checked = datetime.fromisoformat(str(probe.get("checked_at")).replace("Z", "+00:00"))
        except ValueError:
            continue
        if checked.tzinfo is None:
            checked = checked.replace(tzinfo=timezone.utc)
        if timedelta(minutes=-5) <= now - checked.astimezone(timezone.utc) <= timedelta(minutes=30):
            passed = True
            break
    if not passed:
        raise ValueError("No successful probe exists for this exact provider/model pair within the last 30 minutes. Run a new confirmed probe first.")
    output = Path(args.out).expanduser().resolve()
    if output.name.lower() in {"opencode.json", "opencode.jsonc", "settings.json", "claude.json"}:
        raise ValueError("Output must be a separate review file, not an active agent configuration")
    _write_json(output, fragment)
    print(f"Review-only {args.agent} config fragment written to: {output}")
    print("No active agent configuration was modified. Merge manually after reviewing the host schema and backing up.")
    return 0


def command_usage_import(args: argparse.Namespace) -> int:
    path = Path(args.file).expanduser().resolve()
    data = json.loads(path.read_text(encoding="utf-8"))
    result = parse_host_usage_export(data)
    for event in result["events"]:
        record_imported_event(event)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if result["event_count"] else 1


def command_provider_info(args: argparse.Namespace) -> int:
    print(json.dumps(provider_key_guide(args.provider), indent=2, ensure_ascii=False))
    return 0


def command_model_config(args: argparse.Namespace) -> int:
    models_path = Path(args.models_file).expanduser().resolve()
    models_data = json.loads(models_path.read_text(encoding="utf-8"))
    supplied = None
    if args.config_file:
        supplied = json.loads(Path(args.config_file).expanduser().resolve().read_text(encoding="utf-8"))
    document = render_model_config(
        args.harness, args.version, args.target, args.agent_name,
        models_data, supplied, args.official_sources,
    )
    print(json.dumps(document, indent=2, ensure_ascii=False))
    output = Path(args.out).expanduser().resolve()
    if output.name.lower() in {"opencode.json", "opencode.jsonc", "settings.json", "claude.json"}:
        raise ValueError("Output must be a separate review file, not an active agent configuration")
    _write_json(output, document)
    print(f"Review-only model config document written to: {output}")
    print("No active agent configuration was modified. Review, back up, and apply manually.")
    return 0


def command_quality_score(args: argparse.Namespace) -> int:
    path = Path(args.file).expanduser().resolve()
    data = json.loads(path.read_text(encoding="utf-8"))
    ingested = ingest_benchmarks(data)
    quality = score_quality(ingested["records"])
    report = {
        "ingestion": {"accepted": ingested["record_count"], "rejected": ingested["rejected_count"]},
        "quality": quality,
    }
    print(json.dumps(report, indent=2, ensure_ascii=False))
    if args.out:
        _write_json(Path(args.out).expanduser(), report)
    return 0 if quality["model_count"] else 1


def command_harness_info(args: argparse.Namespace) -> int:
    recommendation = harness_recommendation(args.harness, args.version, args.official_sources)
    print(json.dumps(recommendation, indent=2, ensure_ascii=False))
    if not args.version:
        print("\nAsk the running agent harness for its installed version, then re-run with --version.")
        return 2
    return 0


def command_context_snapshot(args: argparse.Namespace) -> int:
    path = Path(args.file).expanduser().resolve()
    data = json.loads(path.read_text(encoding="utf-8"))
    snapshot = parse_context_snapshot(data)
    print(json.dumps(snapshot, indent=2, ensure_ascii=False))
    if args.out:
        _write_json(Path(args.out).expanduser(), snapshot)
    return 0


def command_router_plan(args: argparse.Namespace) -> int:
    catalog = load_catalog()
    profile = inspect_project(args.project)
    agent = args.agent
    if agent == "auto":
        detected = profile["agent_markers"].get("detected")
        if not detected:
            raise ValueError("Agent is not unambiguously detectable from project markers. Supply --agent explicitly.")
        agent = detected
    ranked = rank_routes(catalog.get("routes", []), profile, agent=agent)
    plan = build_failover_plan(ranked, max_routes=args.top)
    print(json.dumps(plan, indent=2, ensure_ascii=False))
    if args.out:
        _write_json(Path(args.out).expanduser(), plan)
    return 0 if plan["route_count"] else 1


def command_benchmark_ingest(args: argparse.Namespace) -> int:
    path = Path(args.file).expanduser().resolve()
    data = json.loads(path.read_text(encoding="utf-8"))
    result = ingest_benchmarks(data)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    if args.out:
        output = Path(args.out).expanduser().resolve()
        _write_json(output, result)
        print(f"\nWrote normalized benchmark report: {output}")
    return 0 if result["record_count"] else 1


def command_context_check(args: argparse.Namespace) -> int:
    from .providers import find_provider_route
    route = find_provider_route(args.model_id, args.provider)
    if route is None:
        raise ValueError("Exact provider/model route not found in cached catalogue")
    context = route.get("context_tokens")
    if not isinstance(context, int) or context <= 0 or route.get("context_scope") not in {"route", "provider-model-metadata"}:
        raise ValueError("Provider/model route context is unknown; canonical model-family metadata alone is insufficient")
    if args.input_tokens < 0 or args.output_tokens < 0 or not 0 <= args.safety_margin < 0.5:
        raise ValueError("Token counts must be non-negative and safety margin must be between 0 and 0.49")
    requested = args.input_tokens + args.output_tokens
    usable = int(context * (1 - args.safety_margin))
    input_limit = route.get("input_tokens")
    output_limit = route.get("output_tokens")
    input_fits = not isinstance(input_limit, int) or args.input_tokens <= input_limit
    output_fits = not isinstance(output_limit, int) or args.output_tokens <= output_limit
    context_fits = requested <= usable
    result = {
        "provider": args.provider,
        "model_id": args.model_id,
        "advertised_context_tokens": context,
        "input_tokens_estimate": args.input_tokens,
        "output_tokens_requested": args.output_tokens,
        "requested_total": requested,
        "safety_margin": args.safety_margin,
        "usable_budget": usable,
        "input_limit": input_limit if isinstance(input_limit, int) else "unknown",
        "output_limit": output_limit if isinstance(output_limit, int) else "unknown",
        "input_limit_fits": input_fits if isinstance(input_limit, int) else "unknown",
        "output_limit_fits": output_fits if isinstance(output_limit, int) else "unknown",
        "context_budget_fits": context_fits,
        "result": "fits-estimate" if context_fits and input_fits and output_fits else "exceeds-safe-budget-or-route-limit",
        "limitation": "Token counts supplied by caller; this command cannot inspect the live agent's hidden conversation context or provider-specific tokenizer.",
    }
    print(json.dumps(result, indent=2))
    return 0 if result["result"] == "fits-estimate" else 1


def command_usage_record(args: argparse.Namespace) -> int:
    event = record_usage(args.provider, args.model_id, args.input_tokens, args.output_tokens, args.requests)
    print(json.dumps(event, indent=2))
    return 0


def command_usage_report(args: argparse.Namespace) -> int:
    print(json.dumps(usage_summary(args.days, args.provider, args.model_id), indent=2))
    return 0


def command_quota_check(args: argparse.Namespace) -> int:
    from .providers import find_provider_route
    route = find_provider_route(args.model_id, args.provider)
    if route is None:
        raise ValueError("Exact provider/model route not found in cached catalogue")
    result = quota_assessment(args.provider, args.model_id, route, args.input_tokens, args.output_tokens)
    print(json.dumps(result, indent=2))
    outcomes = [x.get("result") for x in result["checks"].values()]
    if any(value == "would-exceed-published-limit" for value in outcomes):
        return 1
    if any(value == "unknown" for value in outcomes):
        return 2
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="project-aware-model-recommender",
        description="Read-only discovery and evidence-based free-model compatibility screening.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("sources", help="List registered discovery and benchmark sources")

    refresh = sub.add_parser("refresh", help="Fetch fixed allowlisted catalogue feeds")
    refresh.add_argument("--source", action="append", help="Source ID; repeat to select several")
    refresh.set_defaults(func=command_refresh)

    profile = sub.add_parser("profile", help="Read project metadata without reading source code or executing files")
    profile.add_argument("--project", default=".")
    profile.add_argument("--out")
    profile.set_defaults(func=command_profile)

    recommend = sub.add_parser("recommend", help="Rank candidate model-provider records for a project and agent")
    recommend.add_argument("--project", default=".")
    recommend.add_argument("--agent", choices=["auto", "opencode", "openclaude", "claude-code"], default="auto")
    recommend.add_argument("--free-evidence", choices=["strict", "claims"], default="strict", help="strict accepts third-party live/unfunded evidence only; claims also includes directories/catalogues")
    recommend.add_argument("--allow-unknown-tools", action="store_true", help="Include routes where tool support is unknown; they remain warnings")
    recommend.add_argument("--allow-unknown-protocol", action="store_true", help="Include routes where the API protocol is unknown; they remain unverified and cannot be configured safely")
    recommend.add_argument("--top", type=int, default=10)
    recommend.add_argument("--quality-file", help="Local JSON benchmark export used for a separate weighted quality score")
    recommend.add_argument("--out")
    recommend.set_defaults(func=command_recommend)

    probe = sub.add_parser("probe", help="Send a harmless minimal completion request to a reviewed provider")
    probe.add_argument("--provider", required=True, choices=["openrouter", "nvidia", "google-gemini", "groq", "cerebras", "sambanova", "zai", "cohere"])
    probe.add_argument("--model-id", required=True)
    probe.add_argument("--confirm-request", action="store_true", help="Confirm sending a small live API request that may consume quota or incur charges if free-account terms differ")
    probe.set_defaults(func=command_probe)

    render = sub.add_parser("render-opencode", help="Write a review-only OpenCode JSON fragment after a passing probe")
    render.add_argument("--provider", required=True, choices=["openrouter", "nvidia", "google-gemini", "groq", "cerebras", "sambanova", "zai", "cohere"])
    render.add_argument("--model-id", required=True)
    render.add_argument("--alias")
    render.add_argument("--out", required=True)
    render.set_defaults(func=command_render_opencode)

    render_agent = sub.add_parser("render-agent", help="Write a review-only OpenClaude or Claude Code fragment after a passing probe")
    render_agent.add_argument("--agent", required=True, choices=["openclaude", "claude-code"])
    render_agent.add_argument("--provider", required=True, choices=["openrouter", "nvidia", "google-gemini", "groq", "cerebras", "sambanova", "zai", "cohere"])
    render_agent.add_argument("--model-id", required=True)
    render_agent.add_argument("--alias")
    render_agent.add_argument("--out", required=True)
    render_agent.set_defaults(func=command_render_agent)

    harness = sub.add_parser("harness", help="Version-aware harness adapter recommendation")
    harness_sub = harness.add_subparsers(dest="harness_action", required=True)
    harness_info = harness_sub.add_parser("info", help="Select a reviewed adapter for the caller-supplied harness version")
    harness_info.add_argument("--harness", required=True, help="Harness ID supplied by the agent; any value is accepted")
    harness_info.add_argument("--version", help="Version reported by the running agent harness; ask the agent, do not infer")
    harness_info.add_argument("--official-sources", action="append", default=[], help="Caller-supplied official source URL; repeat to add several")
    harness_info.set_defaults(func=command_harness_info)

    provider = sub.add_parser("provider", help="Reviewed provider endpoint and key set-up guidance")
    provider_info = provider.add_subparsers(dest="provider_action", required=True)
    provider_guide = provider_info.add_parser("info", help="Show key_env, official docs/links and safety steps")
    provider_guide.add_argument("--provider", required=True, help="Provider ID from config/providers.json")
    provider_guide.set_defaults(func=command_provider_info)

    model = sub.add_parser("model", help="Render model configuration for the user's chosen scope")
    model_sub = model.add_subparsers(dest="model_action", required=True)
    model_config = model_sub.add_parser("config", help="Review-only model config from user preference and agent-supplied data")
    model_config.add_argument("--harness", required=True, help="Harness ID supplied by the agent; any value is accepted")
    model_config.add_argument("--version", help="Ask the running agent for its version; do not infer")
    model_config.add_argument("--official-sources", action="append", default=[], help="Caller-supplied official source URL; repeat to add several")
    model_config.add_argument("--target", required=True, choices=sorted(load_targets()["targets"]))
    model_config.add_argument("--agent-name")
    model_config.add_argument("--models-file", required=True)
    model_config.add_argument("--config-file", help="Agent-supplied config, treated as untrusted data")
    model_config.add_argument("--out", required=True)
    model_config.set_defaults(func=command_model_config)

    context_snapshot = sub.add_parser("context-snapshot", help="Validate an explicitly supplied context snapshot")
    context_snapshot.add_argument("--file", required=True)
    context_snapshot.add_argument("--out")
    context_snapshot.set_defaults(func=command_context_snapshot)

    router = sub.add_parser("router", help="Propose an offline failover order from screened candidates")
    router_sub = router.add_subparsers(dest="router_action", required=True)
    router_plan = router_sub.add_parser("plan", help="Build a bounded, review-only failover plan")
    router_plan.add_argument("--project", default=".")
    router_plan.add_argument("--agent", choices=["auto", "opencode", "openclaude", "claude-code"], default="auto")
    router_plan.add_argument("--top", type=int, default=3)
    router_plan.add_argument("--out")
    router_plan.set_defaults(func=command_router_plan)

    benchmark = sub.add_parser("benchmark", help="Validate user-supplied benchmark provenance data (no scraping)")
    benchmark_sub = benchmark.add_subparsers(dest="benchmark_action", required=True)
    ingest = benchmark_sub.add_parser("ingest", help="Validate and normalize a local JSON benchmark file")
    ingest.add_argument("--file", required=True, help="Local JSON file supplied by the user; no network fetch is performed")
    ingest.add_argument("--out", help="Write the normalized report to this file")
    ingest.set_defaults(func=command_benchmark_ingest)
    score = benchmark_sub.add_parser("score", help="Weighted quality score from user-supplied benchmark records")
    score.add_argument("--file", required=True)
    score.add_argument("--out")
    score.set_defaults(func=command_quality_score)

    context = sub.add_parser("context-check", help="Check a supplied input/output token estimate against a model route")
    context.add_argument("--provider", required=True)
    context.add_argument("--model-id", required=True)
    context.add_argument("--input-tokens", type=int, required=True)
    context.add_argument("--output-tokens", type=int, required=True)
    context.add_argument("--safety-margin", type=float, default=0.15)
    context.set_defaults(func=command_context_check)

    usage = sub.add_parser("usage", help="Record or report manually supplied agent/provider token usage")
    usage_sub = usage.add_subparsers(dest="usage_action", required=True)
    usage_record = usage_sub.add_parser("record")
    usage_record.add_argument("--provider", required=True)
    usage_record.add_argument("--model-id", required=True)
    usage_record.add_argument("--input-tokens", type=int, required=True)
    usage_record.add_argument("--output-tokens", type=int, required=True)
    usage_record.add_argument("--requests", type=int, default=1)
    usage_record.set_defaults(func=command_usage_record)
    usage_report = usage_sub.add_parser("report")
    usage_report.add_argument("--days", type=int, choices=[1, 7, 30], default=1)
    usage_report.add_argument("--provider")
    usage_report.add_argument("--model-id")
    usage_report.set_defaults(func=command_usage_report)
    usage_import = usage_sub.add_parser("import", help="Import host-exported usage events from a local JSON file")
    usage_import.add_argument("--file", required=True)
    usage_import.set_defaults(func=command_usage_import)

    quota = sub.add_parser("quota-check", help="Compare a proposed request against published limits and recorded usage")
    quota.add_argument("--provider", required=True)
    quota.add_argument("--model-id", required=True)
    quota.add_argument("--input-tokens", type=int, required=True)
    quota.add_argument("--output-tokens", type=int, required=True)
    quota.set_defaults(func=command_quota_check)

    sub.add_parser("cache-info", help="Show cache location and last refresh timestamp")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "sources":
            _print_sources()
            return 0
        if args.command == "cache-info":
            path = CACHE_DIR / "catalog.json"
            if not path.exists():
                print(f"No catalogue cache. Run refresh. Cache directory: {CACHE_DIR}")
                return 1
            data = json.loads(path.read_text(encoding="utf-8"))
            print(f"Cache: {path}\nGenerated: {data.get('generated_at')}\nRoutes: {data.get('record_count')}")
            return 0
        return int(args.func(args))
    except (ValueError, FileNotFoundError, OSError, RuntimeError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
