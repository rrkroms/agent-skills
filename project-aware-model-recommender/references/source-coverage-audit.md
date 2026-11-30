# Source Coverage Audit

## Scope and method

This audit was produced from the reviewed local configuration and documentation only:

- `config/model-feeds.json`, `config/reference-sources.json`, `config/benchmark-sources.json`
- `references/source-registry.md`
- `recommender/sources.py`, `recommender/normalize.py`, `recommender/security.py`
- `schemas/`

No live refresh, scraping, repository clone, package install or external code execution was performed. Fields not documented locally remain `unknown`; they must not be assumed from a website or dashboard. A URL in any source registry is never an authorization to fetch a new host: the hostname must also be compiled into `recommender/security.py`.

## Machine-collected sources (active)

| Source | URL | Data available | Evidence value | Freshness rule | Integration status | Remaining uncertainty |
|---|---|---|---|---|---|---|
| FreeInference.dev | `https://www.freeinference.dev/data/providers.json` | Provider/model names, free classification, stated limits, verification method | Discovery + third-party source claim | Source `verified` timestamp; no strict acceptance on its own | Implemented (`parser: freeinference`) | Feed does not consistently include exact API model IDs; records without one are discovery-only |
| F24 SALES | `https://www.f24-sales.com/v1/models` | Exact model ID, provider slug, candidate base URL, free flag, status, last-test time | Third-party unfunded/no-card route test; strict-only when all exact fields present and recent | 36 hours | Implemented (`parser: f24`) | Public index may omit full route details; candidate base URL is untrusted evidence and never used for probing |
| LLMs.free | `https://llms.free/data.json` | Providers, offers, exact API model IDs, active/ended status, limits, verification dates | Third-party verified offer; strict-only when provider verified, offer active, classification recognized, timestamp fresh | 14 days | Implemented (`parser: llmsfree`) | Third-party status is not proof of this user's account eligibility or remaining quota |
| OpenRouter | `https://openrouter.ai/api/v1/models` | Exact model IDs, context, pricing metadata, supported parameters | Model metadata + exact route identity | Source `checked_at` recorded at refresh | Implemented (`parser: openrouter`) | `:free` suffix or zero price does not prove recurring entitlement or current quota |
| Models.dev | `https://models.dev/api.json?type=all` | Canonical model/provider metadata, context/output limits, modalities, tool metadata | Canonical model metadata only | Source `checked_at` recorded at refresh | Implemented (`parser: modelsdev`) | Metadata is not free-access verification; no account or quota evidence |

All five are fixed HTTPS JSON endpoints with a compiled hostname allowlist, redirect refusal, public-DNS checks and bounded responses. Their evidence dimensions remain separate in normalized records.

## Reference-only sources (not fetched)

| Source | Category | Why it is not a machine collector | Possible future value |
|---|---|---|---|
| F24 SALES `litellm-free.yaml` | Structured route export | YAML is not parsed in V1; automatic import/activation is deliberately out of scope | Exact provider/model mapping; would require a strict schema parser and zero execution of hooks/scripts |
| F24 SALES importer repository | Project repository | Documentation/metadata review only; cloning, installing, containers, SQL and scripts are prohibited | Overlap analysis for route discovery |
| Free Coding Models website | Dynamic dashboard | JavaScript app; no documented machine feed reviewed here; scraping a dashboard is not authorized | Latency/stability and OpenCode integration ideas |
| Free Coding Models repository | Project repository | V1 does not download, install, import or execute its code | Local router and live-test overlap analysis |
| Hugging Face Inference Providers docs | Documentation | Provider coverage docs, not a free-tier feed; provider availability is not free access | Provider list cross-check only |
| NVIDIA Build catalogue | Model catalogue page | Per-model pages/trial terms; no documented machine-readable feed reviewed here | NVIDIA model metadata cross-check |
| Google Gemini API pricing | Official pricing page | Documented terms page, not a quota/entitlement API; quotas change | Official free-tier terms reference only |
| Artificial Analysis | Benchmark site | No documented public data feed reviewed here; dynamic leaderboards must not be scraped | Benchmark provenance reference |
| SWE-bench Verified | Benchmark site | Score tables are references; no stable feed reviewed | Benchmark record IDs/task versions |
| Aider leaderboard | Benchmark site | Different editions/settings are not interchangeable | Harness-specific benchmark reference |
| BFCL | Benchmark leaderboard | Tool-call benchmark result is not provider-route tool support | Function-calling benchmark reference |
| Terminal-Bench | Benchmark site | Results depend on harness/tools/environment | Terminal-agent benchmark reference |

Provider probe support in `config/providers.json` (`openrouter`, `nvidia`, `google-gemini`, `groq`, `cerebras`, `sambanova`, `zai`, `cohere`) is a reviewed endpoint registry, not a source collector and not proof of a free tier.

## Key distinctions confirmed

- A website that lists models is not the same as an API that can be safely consumed.
- A model catalogue is not an exact provider route; only exact provider/model IDs can be routed or configured.
- Third-party free claims, official provider terms, successful inference, account entitlement and remaining quota are separate evidence dimensions.
- Benchmark scores are not provider-route runtime measurements. `policies/benchmark-policy.md` and `schemas/benchmark.schema.json` now define provenance fields for user-supplied results; no score is scraped or merged.

## Promotion criteria for any new collector

A reference-only source may be promoted only after all of the following are documented and reviewed:

1. Exact fixed HTTPS endpoint and schema.
2. Hostname added to the compiled allowlist in `recommender/security.py`.
3. Source-specific parser with normalized evidence fields that preserve provenance.
4. Negative tests for malformed, stale and empty responses.
5. Terms/rate constraints and no automatic external-code execution or import.
6. Clear statement of which evidence dimension the feed can and cannot establish.

## Recommendations

- **Do not add a collector in this increment.** None of the reference-only entries currently has a reviewed machine-readable endpoint plus documented schema in the local material.
- **Highest-value review candidate:** F24 SALES `litellm-free.yaml`. It is structured and overlaps directly with exact route discovery, but any future parser must validate a strict schema and never import or execute YAML hooks, scripts or provider configuration.
- **Second candidate:** an official, documented machine feed for NVIDIA Build or Google Gemini free-tier terms. The current pages are references, not machine endpoints; promote only if a stable documented feed exists.
- Benchmark sources remain reference-only until a documented, permitted data interface exists. User-supplied results are handled by `benchmark ingest`.

## Verification basis

Findings above reflect the checked-in config and docs only. Live refresh was not performed; endpoint reachability, current schema shape, rate limits and response contents remain unverified in this environment.
