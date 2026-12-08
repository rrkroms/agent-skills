# Source Registry Notes

Registries: `config/model-feeds.json` (fetched), `config/reference-sources.json` and `config/benchmark-sources.json` (listed only). See `references/source-coverage-audit.md` for the full coverage matrix and source-promotion criteria.

Machine-readable feeds currently registered:

| Source | Feed | Main value | Evidence limitation |
|---|---|---|---|
| FreeInference.dev | `https://www.freeinference.dev/data/providers.json` | Provider/model names, free-tier claims, limits, access type and evidence method | Current feed does not consistently publish exact API model IDs; records without an ID are discovery-only and cannot be routed/configured |
| F24 SALES | `https://www.f24-sales.com/v1/models` | Exact model ID, route provider slug, candidate base URL, free flag, availability status and last-test timestamp | Its base URL is untrusted metadata; V1 never calls it directly and only probes separately reviewed provider endpoints |
| LLMs.free | `https://llms.free/data.json` | Verified-provider/no-card claims, limits, compatibility | Provider status probes are not model-specific billing proof |
| OpenRouter | `https://openrouter.ai/api/v1/models` | Exact model IDs, context, pricing metadata and supported parameters | Pricing/catalogue does not establish all account quotas |
| Models.dev | `https://models.dev/api.json?type=all` | Canonical model/provider metadata | Metadata is not free access verification |

Reference-only sources (not fetched automatically in V1): Free Coding Models website and repository, Hugging Face Inference Providers, NVIDIA Build, Google Gemini pricing, Artificial Analysis, SWE-bench Verified, Aider leaderboard, Berkeley Function Calling Leaderboard and Terminal-Bench. Free Coding Models already advertises a live provider/model catalogue, latency/stability probing, a local router and OpenCode extensions; V1 studies it for overlap but does not download or execute its code.

## Why not fetch everything?

Some sites expose structured JSON, others expose web dashboards or JavaScript applications. V1 deliberately fetches only documented, machine-readable JSON endpoints. It does not download repositories, npm packages, shell scripts, provider SDKs, notebooks or browser code. New feeds require a fixed endpoint, schema review, domain allowlist update, size/time limit, and parser tests.

F24 also publishes `https://www.f24-sales.com/litellm-free.yaml`, a route-oriented LiteLLM export. It is reference-only in V1 because YAML parsing and any import/activation are intentionally out of scope. The related `f24sales/litellm-free` repository is metadata-only review material; V1 does not clone it, install its dependencies, run its scripts, build its containers or import its SQL.


## Strict-evidence interpretation

A source-reported live probe is not equivalent to an unfunded-account test. F24 exact route entries need a provider slug, base URL, active status and recent `last_tested` timestamp; a route-index string alone is discovery-only. LLMs.free offers are considered source-verified only when provider status is `verified`, the exact offer status is `active`, the source verification timestamp is fresh, and the free-type is a recognized free or trial category. Strict evidence freshness is limited to 36 hours for F24 route tests and 14 days for LLMs.free verification. None of these checks proves the current user's account entitlement or remaining quota.
