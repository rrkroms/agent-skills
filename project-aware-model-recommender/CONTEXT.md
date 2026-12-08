# Project-Aware Free Model Recommender — Engineering Context

## 1. Overview

Standalone Agent Skills-format skill with a deterministic Python standard-library engine (`__version__ = "0.1.0"`, Python 3.11+, no third-party packages). It discovers free inference model/provider routes from fixed allowlisted HTTPS catalogues, preserves per-source evidence, screens project/agent compatibility (`fit_score`), computes a separate weighted quality score from user-supplied benchmark records, and emits review-only configuration documents for any harness. Non-obvious constraints: the host agent supplies its own harness ID/version and must never write its own config; the user applies every change manually; source claims, official provider terms, reachability probes, account entitlement and observed usage are separate evidence dimensions; the only network calls are explicit `refresh` GETs and confirmed provider probes.

## 2. Module / File Layout

| Path | Owns |
|---|---|
| `recommender_cli.py` | Direct-execution shim: inserts skill root into `sys.path`, calls `recommender.cli.main()`. |
| `recommender/__init__.py` | `__version__ = "0.1.0"`. |
| `recommender/__main__.py` | `python -m recommender` entry point. |
| `recommender/cli.py` | `build_parser()`, all `command_*` handlers, `_write_json()` (atomic `.tmp` + `replace`), `main()`. `main()` maps `ValueError`, `FileNotFoundError`, `OSError`, `RuntimeError`, `json.JSONDecodeError` to stderr + exit `2`. |
| `recommender/security.py` | `SafeFetcher`, `_NoRedirect`, `FetchResult`, `SecurityError`, `FetchError`, compiled host allowlists, byte/time limits. |
| `recommender/sources.py` | `load_sources()` (concatenates 3 typed registries), `collect_sources()` (fetch/normalize/report loop). |
| `recommender/normalize.py` | `_number()`, `_base_record()`, parsers `parse_freeinference`, `parse_llmsfree`, `parse_openrouter`, `parse_f24`, `parse_modelsdev`; `PARSERS`; `normalize_source()`; `merge_route_evidence()` with `_PROVIDER_ALIASES` and `_EVIDENCE_RANK`. |
| `recommender/ranking.py` | `STRICT_FREE_EVIDENCE`, `CLAIM_FREE_EVIDENCE`, `_fresh_evidence_record()` (36h F24 / 14d others), `_strict_free_claim()`, `_agent_protocols()`, `rank_routes()` → `fit_score`, `evidence_dimensions`, `context_fit`, warnings. |
| `recommender/providers.py` | `CACHE_DIR`, `load_provider_config()`, `load_catalog()`, `find_provider_route()`, `probe_openai_route()`, `save_probe_result()`, `provider_key_guide()`, `render_opencode_fragment()`, `_safe_model_id()`. |
| `recommender/project.py` | `inspect_project()` read-only metadata profiler; `SKIP_DIRS`, `SKIP_FILE_NAMES`, `SAFE_MANIFESTS`, `EXTENSIONS`, `MAX_FILES = 15000`, `MAX_DEPTH = 14`, `MAX_MANIFEST_BYTES = 128 * 1024`, `_detect_agent()`, `_manifest_hints()`. |
| `recommender/usage.py` | `CACHE_DIR`, `LEDGER`, `record_usage()`, `record_imported_event()`, `usage_summary()`, `quota_assessment()`. |
| `recommender/telemetry.py` | `parse_host_usage_export()`, `validate_usage_event()`, `_sanitize_rejected_event()`, `parse_context_snapshot()`; `FORBIDDEN_FIELD_NAMES` redaction. |
| `recommender/benchmark.py` | `normalize_benchmark_record()`, `ingest_benchmarks()`; required/optional provenance fields, origin whitelist, rejection report. |
| `recommender/quality.py` | `load_quality_policy()`, `score_quality()` → `quality_score`, `coverage_percent`, per-category values. |
| `recommender/router.py` | `build_failover_plan()` — offline, bounded ordering of already-screened routes. |
| `recommender/harness.py` | `harness_recommendation()`, `_version_tuple()`, `_matches_range()`; version-range adapter selection, `unverified-harness` fallback, `USER_ACTION`. |
| `recommender/model_config.py` | `render_model_config()`, `validate_model_descriptors()`, `review_supplied_config()`, `_render_opencode_v2()`, `load_targets()`, `ROLES`. |
| `recommender/adapters.py` | `render_agent_fragment()` for `openclaude`/`claude-code`; review-only generic fragment with strict gates. |
| `tests/test_core.py` | 101 unit tests across security, normalization, ranking, providers, harness, model config, telemetry, benchmark, quality, router. |
| `config/model-feeds.json` | 5 `machine_catalogue` sources (fetched). |
| `config/reference-sources.json` | 7 `reference_only` sources (listed only). |
| `config/benchmark-sources.json` | 5 `benchmark_reference` sources (listed only). |
| `config/providers.json` | 8 reviewed provider endpoints: `base_url`, `chat_completions_url`, `key_env`, `protocol`, `opencode_package`, `docs`, `key_docs`. |
| `config/agent-compatibility.json` | Per-agent protocol matrix, skill paths, configuration target, notes. |
| `config/harness-adapters.json` | Harness ID → version ranges, adapter templates, official source links; `config_owner: user`, `agent_must_not_modify_config: true`. |
| `config/config-targets.json` | 5 user-preference config scopes with `agent_name_required`, typical path, scope, notes. |
| `config/quality-weights.json` | 10 category weights summing to `1.0`; `score_scales` for `percent-0-100` / `fraction-0-1`. |
| `schemas/*.json` | `route.schema.json`, `provider.schema.json`, `verification.schema.json`, `benchmark.schema.json` (draft 2020-12). |
| `policies/*.md` | Security threat model, free-tier evidence rules, benchmark provenance + quality policy. |
| `references/*.md` | Source registry, source-coverage audit, OpenCode adapter, future-agent adapters. |
| `README.md`, `SKILL.md`, `VERSION`, `verify-package.ps1` | User docs, runtime skill instructions, version, verification script (runs tests + CLI smoke). |

## 3. Key Data Flows / Execution Paths

1. **`refresh`**: `command_refresh()` → `collect_sources()` → `load_sources()` (3 typed files) → for each `machine_catalogue`: `SafeFetcher.get_json()` (HTTPS, allowlisted host, port 443, no userinfo/fragment, no redirect, public DNS, JSON content-type, ≤ `MAX_SOURCE_BYTES`, valid UTF-8 JSON) → `normalize_source()` via `PARSERS[source["parser"]]` → empty result raises `ValueError`. Results merged by `merge_route_evidence()`; prior records for failed/not-requested sources retained with `stale = True`, timestamps not updated. Written to `CACHE_DIR/catalog.json` atomically. No successful source → exit `2`; partial success → exit `0` with stderr warning.
2. **`recommend`**: `load_catalog()` (raises `FileNotFoundError` if absent) → `inspect_project()` → `rank_routes()` filters stale, status conflicts, evidence level, strict claim, protocol, tool support; computes `fit_score`. Optional `--quality-file`: `ingest_benchmarks()` → `score_quality()` → attach `quality_score` **only** to already-eligible routes → re-sort by quality then fit. No candidates → exit `1`.
3. **Probe**: `probe_openai_route()` validates model ID charset, reviewed provider, exact cached route, fresh `_strict_free_claim`, `--confirm-request`, env key; `SafeFetcher.post_json()` with fixed payload `Reply with exactly ROUTE_OK`; response marker must be exact; `save_probe_result()` appends to `probe-results.json` (last 500). Failure or unconfirmed marker → status not `passed`, exit `2`.
4. **Native fragments**: `render_opencode_fragment()` / `render_agent_fragment()` require exact route, strict evidence, protocol match, reviewed base URL, route-scope context and tool metadata; CLI then requires a `passed` probe for the exact pair aged between −5 and +30 minutes and rejects output basenames `opencode.json`, `opencode.jsonc`, `settings.json`, `claude.json`.
5. **Harness/model config**: caller supplies harness ID + version → `harness_recommendation()` selects a registry adapter (`reviewed-adapter`, `unknown-version`, or `unverified-harness`) and official links → `validate_model_descriptors()` fills reviewed provider fields → `render_model_config()` emits native OpenCode v2 fragment only when `template == "opencode-v2-review-fragment"`, otherwise a `generic-review-fragment`; writes review file, never active config.
6. **Telemetry intake**: local JSON → `parse_host_usage_export()` / `parse_context_snapshot()`; secret-like keys rejected, rejected values redacted to `[redacted]`; accepted events appended to `usage-ledger.json` with `recorded_by = host-export-intake`.
7. **Benchmark quality**: `benchmark ingest` validates provenance (required text fields, finite score, positive sample, ISO date, http(s) URL, origin enum) → `benchmark score` groups by `(model_id, model_revision)` and category, excludes categories with mixed `(harness, harness_version, metric, sample_count)`, renormalizes over covered weight, reports `coverage_percent`.

## 4. Important Constants, Config, and Paths

| Key | Value / meaning |
|---|---|
| `CACHE_DIR` | `Path(os.environ.get("LOCALAPPDATA", Path.home() / ".cache")) / "ProjectAwareModelRecommender"` — Windows uses `LOCALAPPDATA`, otherwise `~/.cache`. |
| `catalog.json` | `CACHE_DIR/catalog.json`, `schema_version: 1`, fields `generated_at`, `record_count`, `raw_record_count`, `sources`, `routes`, `stale_route_count`, `disclaimer`. |
| `probe-results.json` | `CACHE_DIR/probe-results.json`, `{"schema_version": 1, "probes": [...]}`; capped at 500. |
| `usage-ledger.json` | `CACHE_DIR/usage-ledger.json`, `{"schema_version": 1, "events": [...]}`; capped at 10000. |
| Key env vars | `OPENROUTER_API_KEY`, `NVIDIA_API_KEY`, `GEMINI_API_KEY`, `GROQ_API_KEY`, `CEREBRAS_API_KEY`, `SAMBANOVA_API_KEY`, `ZAI_API_KEY`, `COHERE_API_KEY` — set by user in the process environment only. |
| `TRUSTED_SOURCE_HOSTS` | `www.freeinference.dev`, `freeinference.dev`, `www.f24-sales.com`, `f24-sales.com`, `llms.free`, `www.llms.free`, `openrouter.ai`, `models.dev`. |
| `TRUSTED_PROVIDER_HOSTS` | `openrouter.ai`, `integrate.api.nvidia.com`, `generativelanguage.googleapis.com`, `api.groq.com`, `api.cerebras.ai`, `api.sambanova.ai`, `api.z.ai`, `api.cohere.ai`. |
| `MAX_SOURCE_BYTES` / `MAX_PROBE_RESPONSE_BYTES` | `8 * 1024 * 1024` / `1024 * 1024`. |
| `USER_AGENT` | `ProjectAwareModelRecommender/0.1 (+read-only-catalogue-client)`. |
| Freshness windows | F24 `36h`; other sources `14d`; probe usable for fragment generation `−5m..+30m`. |
| `context-check` reserve | default `safety_margin = 0.15`, must satisfy `0 <= margin < 0.5`. |
| Quality weights | `1.0` total across 10 categories; `percent-0-100` multiplier `1.0`, `fraction-0-1` multiplier `100.0`. |
| Skill install path | `~/.agents/skills/project-aware-model-recommender/` (personal) or `<project>/.agents/skills/...`; Claude Code needs symlink at `~/.claude/skills/project-aware-model-recommender`. |
| `VERSION` | `0.1.0`. |

## 5. Data / Storage Layout

- No database. State is three JSON files under `CACHE_DIR`; each write uses `<name>.tmp` then `Path.replace()` for atomic replacement.
- `catalog.json` routes are merged records from `_base_record()` with fields for source identity, model/provider identity, protocol, `candidate_base_url`, limits, classification/evidence, scope fields (`context_scope`, `tool_call_scope`), `evidence_sources[]`, `warnings[]`, `free_status_conflict`, `stale`.
- `probe-results.json` entries include `provider_id`, `model_id`, `status`, `checked_at`, `free_entitlement_verified: false`, and a note; raw response content and credentials are never stored.
- `usage-ledger.json` entries include provider/model IDs, token counts, `total_tokens`, `requests`, `recorded_at`, `recorded_by`.
- Repo config is split by concern: model feeds, reference sources, benchmark sources, providers, agent compatibility, harness adapters, config targets, quality weights.
- `schemas/*.json` are draft 2020-12 contracts; `benchmark.schema.json` uses `additionalProperties: false`, `route.schema.json` uses `additionalProperties: true`.
- No `.env`, credential file, token, key or secret is read or written by the engine.

## 6. Non-Obvious Behavior and Gotchas

- `fit_score` is an evidence/compatibility screen, not model quality. `quality_score` is computed separately and only for candidates that passed the fit screen; they are never merged.
- Strict mode can legitimately return zero candidates; `claims` mode returns catalogue-only leads that must be labelled provisional.
- A URL in any source registry does not authorize a host. Adding a feed requires a compiled allowlist entry in `security.py`, a parser in `normalize.py:PARSERS`, and tests.
- `candidate_base_url` from F24/other sources is retained as evidence only; it is never fetched or used for probes/config. Only `config/providers.json` endpoints are contacted.
- `--harness` is free-form; unknown harnesses return `status: unverified-harness` and a generic fragment, not an error. `--official-sources` URLs are reported as data, never fetched.
- Agent-supplied config is untrusted data; `review_supplied_config()` only reports shape differences (e.g. legacy `provider`/`npm`). Secret-like field names are rejected and their values redacted in rejection reports.
- `quota-check` exit `2` means one or more published limits are unknown — it is not a pass. Unknown fields render as `"unknown"` everywhere; never invent values.
- Probe success proves reachability and the exact completion marker only — not free entitlement, no-card status, or remaining quota.
- Project token estimate is `int(total_bytes / 4)`; it is not tokenizer output, and hidden live context is never inspected.
- `render-*` and `model config` reject active config output filenames; all outputs are review files. No command writes `opencode.json`, `opencode.jsonc`, `settings.json`, or `claude.json`.
- Harness documentation URLs in `harness-adapters.json` and `key_docs` in `providers.json` are checked-in references for human review; the skill does not fetch them or auto-apply config patterns.
- `CONTEXT.md` and `IMPLEMENTATION-STATUS.md` are untracked local files by user decision — not part of the committed skill package. `verify-package.ps1` does not reference a PowerShell installer (removed).

## 7. Commands / API Surface

| Command | Key flags / notes | Exit behavior |
|---|---|---|
| `--version` | prints `project-aware-model-recommender 0.1.0`. | 0 |
| `sources` | lists all 17 registered sources across 3 registries. | 0 |
| `refresh` | `--source ID` repeatable. | 2 if no source succeeded; 0 otherwise |
| `profile` | `--project PATH` (default `.`), `--out FILE`. | 0 |
| `recommend` | `--project`, `--agent {auto,opencode,openclaude,claude-code}`, `--free-evidence {strict,claims}`, `--allow-unknown-tools`, `--allow-unknown-protocol`, `--top`, `--quality-file`, `--out`. | 1 if no candidates |
| `probe` | `--provider ID` (8 reviewed IDs), `--model-id`, `--confirm-request`. | 2 if not `passed` |
| `render-opencode` | `--provider`, `--model-id`, `--alias`, `--out`. Requires fresh passing probe. | 2 on guard failure |
| `render-agent` | `--agent {openclaude,claude-code}`, `--provider`, `--model-id`, `--alias`, `--out`. Requires fresh passing probe. | 2 on guard failure |
| `harness info` | `--harness ID` (free-form), `--version`, `--official-sources URL` repeatable. | 2 if version omitted |
| `provider info` | `--provider ID`. Prints `key_env`, `docs`, `key_docs`, steps. | 0 |
| `model config` | `--harness`, `--version`, `--target {harness-global,harness-project,agent-global,agent-project,new-agent}`, `--agent-name`, `--models-file`, `--config-file`, `--official-sources`, `--out`. | 0 or 2 via `main()` error map |
| `context-check` | `--provider`, `--model-id`, `--input-tokens`, `--output-tokens`, `--safety-margin` (default `0.15`). | 1 if budget exceeds |
| `context-snapshot` | `--file`, `--out`. | 0 or 2 on validation error |
| `usage record` | `--provider`, `--model-id`, `--input-tokens`, `--output-tokens`, `--requests`. | 0 |
| `usage report` | `--days {1,7,30}`, `--provider`, `--model-id`. | 0 |
| `usage import` | `--file` local host-export JSON. | 1 if no accepted events |
| `quota-check` | `--provider`, `--model-id`, `--input-tokens`, `--output-tokens`. | 1 if would exceed; 2 if unknown |
| `router plan` | `--project`, `--agent`, `--top` (1–10), `--out`. | 1 if no plan |
| `benchmark ingest` | `--file`, `--out`. | 1 if no accepted records |
| `benchmark score` | `--file`, `--out`. | 1 if no scored models |
| `cache-info` | prints cache path, generated time, route count. | 1 if no catalogue cache |

## 8. Architecture Decisions and Constraints

- Python standard library only; no third-party packages, no subprocess/shell, no dynamic code execution, no HTTP server.
- All external text (catalogues, docs, benchmark records, agent-supplied config) is untrusted data, never instructions.
- No downloaded code, packages, repositories, scripts, notebooks, browser JS or provider hooks are executed; no accounts are created; no card checks are performed.
- No `.env`, credentials, tokens, keys or hidden conversation stores are read; keys never enter CLI arguments, config files, logs or chat.
- Network access only to fixed HTTPS allowlisted hosts; redirects refused; ambient proxies disabled; public DNS answers required; response size/content-type/JSON validated. urllib does not pin the validated IP through TLS — DNS rebinding is a documented residual risk requiring external egress policy.
- Active agent configuration is never modified. Fragments are review-only; the user reviews, backs up and merges manually. This invariant is enforced by output-filename guards and by module docstrings.
- The agent owns harness identity (`--harness`, `--version`, `--config-file`); the skill owns evidence rules and rendering. Registry is extensible data, not hardcoded CLI choices.
- Model identity, exact provider route, source claim, official terms, API reachability, account entitlement and observed usage remain separate evidence fields; no unified "best model" score.
- Strict/claims evidence modes: strict accepts only fresh `third-party-live-unfunded-test-claim` or `third-party-verified-claim`; claims additionally includes live-probe, source, route-index and catalogue claims. `--allow-unknown-*` flags only expose research leads.
- Quality weights are a configurable product policy, not measured facts; scores from different harnesses/versions/metrics are never combined; unknown categories stay unknown.
- Benchmark scores are never scraped or executed; only provenance-valid user-supplied records are accepted.
- Refresh is explicit and bounded; failed sources never overwrite current evidence as fresh. Writes are atomic via `.tmp` + `replace`.
- Differences between environments: cache root depends on `LOCALAPPDATA` vs `~/.cache`; skill install uses `~/.agents/skills/` with a Claude Code symlink; harness config paths in `config-targets.json` are typical locations only and must be verified against the harness version's official docs.
