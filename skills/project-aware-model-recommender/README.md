# Project-Aware Free Model Recommender

A standalone Agent Skill backed by a deterministic, Python-standard-library local engine. It discovers free inference model/provider routes, preserves source evidence, screens project and agent compatibility, checks declared context/quota constraints, and prepares review-only OpenCode configuration fragments.

**V1 is deliberately conservative.** It does not install packages, run downloaded code, read source-code bodies, inspect secrets, modify active agent configuration, or claim that an API response proves free entitlement.

## What is implemented

- Multi-source registry for FreeInference.dev, F24 SALES, LLMs.free, OpenRouter, Models.dev, Free Coding Models, Hugging Face, NVIDIA Build, Google AI Studio and benchmark references.
- Fixed HTTPS JSON collectors for the five machine-readable catalogues.
- Exact-host allowlisting, TLS validation, redirect refusal, DNS public-address checks, response-size/content-type limits and no ambient proxy use.
- Explicit confirmation and fresh strict-free evidence required before a live probe; probe cache expires for config generation after 30 minutes.
- Normalized records that keep model identity, provider route, free evidence, capability metadata, limits and source timestamps separate.
- Read-only project profiler. It examines filenames/file metadata and a small allowlist of dependency manifests; skips symlinks, secrets and common generated/vendor directories; never executes project files.
- Project and agent profiling with transparent evidence/compatibility screening. V1 uses project-size/context fit, protocol and tool compatibility; it does not yet use language-specific benchmark scores or infer task quality from file extensions. It is not a coding benchmark.
- Explicit context budget check with a safety reserve.
- Local usage ledger for usage events explicitly supplied by the user/host. V1 does not intercept agent API traffic.
- Minimal, harmless OpenAI Chat Completions route probe for reviewed provider endpoints only.
- OpenCode JSON fragment generation after a passing probe and adequate metadata. The active config is never modified.
- Future-agent compatibility definitions for OpenClaude and Claude Code, without claiming those adapters are implemented in V1.

## Requirements

- Python 3.11 or newer.
- No third-party Python packages.
- Network access only for `refresh` and explicit provider probes.

## Quick start (Windows PowerShell)

From this folder:

```powershell
py -3 --version
py -3 .\recommender_cli.py sources
py -3 .\recommender_cli.py profile --project "C:\path\to\your\project"
py -3 .\recommender_cli.py refresh
py -3 .\recommender_cli.py recommend --project "C:\path\to\your\project" --agent opencode --free-evidence strict
```

`refresh` contacts only the fixed machine endpoints in `config/model-feeds.json`. Reference-only and benchmark sources live in `config/reference-sources.json` and `config/benchmark-sources.json`; they are listed but never fetched. It does not download source code or run external content. Catalogue and probe caches are written under `%LOCALAPPDATA%\ProjectAwareModelRecommender` on Windows, or `~/.cache/ProjectAwareModelRecommender` elsewhere.

## Commands

```text
--version
sources
provider info --provider ID
harness info --harness ID [--version VERSION] [--official-sources URL]...
model config --harness ID --version V --target TARGET --models-file FILE --out REVIEW_FILE [--agent-name NAME] [--config-file FILE] [--official-sources URL]...
refresh [--source SOURCE_ID ...]
profile [--project PATH] [--out FILE]
recommend --project PATH --agent {auto,opencode,openclaude,claude-code} [--free-evidence {strict,claims}] [--allow-unknown-tools] [--allow-unknown-protocol] [--quality-file FILE]
context-check --provider ID --model-id ID --input-tokens N --output-tokens N [--safety-margin 0.15]
context-snapshot --file PATH [--out FILE]
usage record --provider ID --model-id ID --input-tokens N --output-tokens N [--requests N]
usage report [--days {1,7,30}] [--provider ID] [--model-id ID]
usage import --file HOST_EXPORT_JSON
router plan [--project PATH] [--agent {auto,opencode,openclaude,claude-code}] [--top N] [--out FILE]
probe --provider ID --model-id ID --confirm-request
render-opencode --provider ID --model-id ID --out REVIEW_FILE [--alias ALIAS]
render-agent --agent {openclaude,claude-code} --provider ID --model-id ID --out REVIEW_FILE [--alias ALIAS]
quota-check --provider ID --model-id ID --input-tokens N --output-tokens N
benchmark ingest --file LOCAL_JSON [--out REPORT_FILE]
benchmark score --file LOCAL_JSON [--out REPORT_FILE]
cache-info
```

### Evidence levels

- `third-party-live-unfunded-test-claim`: source says the exact provider/model route passed real requests using unfunded accounts with no linked payment method. Strict mode also requires exact provider/model mapping, an active route and a test timestamp within 36 hours.
- `third-party-live-probe-claim`: a directory reports a live probe, but does not necessarily establish free-tier terms or unfunded-account conditions. Claims mode only.
- `third-party-verified-claim`: provider and active offer are marked verified by LLMs.free; strict mode also checks the free/trial classification, exact model offer and a verification date within 14 days. This remains third-party evidence, not proof of this user's account eligibility.
- `third-party-route-index-claim`: F24 public index entry. It is useful for discovery, but lacks a sufficient exact provider/credential mapping for strict recommendation or configuration.
- `third-party-source-claim`: ordinary directory/provider claim.
- `public-catalogue-only`: model/pricing listing, not a tested free entitlement.
- `model-metadata-only`: context/pricing/capability metadata; not a free tier claim.
- `discovery-only`: not sufficient to recommend as verified free.

A provider API probe checks reachability and an exact harmless completion marker only. It does not establish the billing state of the account used for the probe. Even strict-mode recommendations are labelled source-verified and remain subject to user-account eligibility and current provider terms. Use the source's evidence and official provider terms separately.

## Benchmark evidence (user-supplied only)

`benchmark ingest` validates a local JSON file of benchmark records against the provenance fields in `policies/benchmark-policy.md`. The engine does **not** scrape leaderboards, run benchmarks, fetch any URL from the file, or merge scores. Each accepted record is normalized with its own harness, model revision, sample size and origin; rejected records are reported without being treated as instructions. See `schemas/benchmark.schema.json` for the required fields. Benchmark results remain a separate evidence dimension from provider-route reliability and agent compatibility.

## Usage telemetry intake

`usage import` accepts a local JSON export of usage events supplied explicitly by the user or host agent. Events are validated (`schemas/` contract equivalent in `recommender/telemetry.py`), secret-like fields are rejected, and accepted events are appended to the local ledger with `recorded_by = host-export-intake`. This is the supported intake boundary for a future host plugin/API. The engine does **not** intercept API traffic, read hidden conversation stores, read `.env`/credentials, or infer remaining provider quota from an export.

## Offline failover planning

`router plan` proposes a bounded failover order from candidates that already passed the cached evidence/compatibility screen. It performs no network calls, launches no processes, and never switches a host model automatically. A plan does not prove current availability, free entitlement, remaining quota or host-native tool calling; re-check evidence before use.

`context-snapshot` validates a caller-supplied token snapshot from a local JSON file. It never reads hidden conversation stores, session databases or provider requests; the counts remain caller estimates, not tokenizer output or a live context reading.

## Harness version and configuration ownership

`harness info` accepts **any harness ID supplied by the agent** — the CLI does not hardcode a supported list. A known harness selects its version-matched adapter and official source links from `config/harness-adapters.json`. An unknown harness returns `status: unverified-harness` with a generic review-only result instead of an error; supply `--official-sources` (repeatable) to attach official URLs as caller data. The engine does not fetch or execute those links.

**The host agent must not modify its own configuration.** The output is a recommendation for the user, who reviews, backs up and applies any change manually. The skill only produces review-only fragments.

## Quality score (separate from fit_score)

`benchmark score` computes a weighted quality score **only** from user-supplied, provenance-valid benchmark records. Weights are a configurable product policy in `config/quality-weights.json` (Coding 20%, Agentic/Tool Use 20%, Instruction Following 15%, Reasoning 10%, Long-Context 10%, Reliability 8%, Math 5%, Knowledge 5%, Vision 4%, Structured Output 3%). Categories with mixed harness/version/metric are excluded; unknown categories are reported, never invented. The result is a separate `quality_score` with `coverage_percent` — it is **not** merged into `fit_score` and does not prove free access or reliability.

**Ordering:** fit/evidence screening happens first; quality is applied only to candidates that pass that screen, then those eligible candidates are ranked by `quality_score` (fit score second). A fit-rejected route never receives a quality score. `benchmark score` is a standalone utility, not a later stage of recommendation.

Pass `--quality-file` to `recommend` to apply this ordering; both scores are always shown separately.

## API key guidance

`provider info --provider ID` prints the reviewed `key_env`, base URL, protocol, official docs link, and an official **key/account link** (`key_docs`) from `config/providers.json`, plus safe-handling steps. Links are references for human review — the skill never fetches them, creates accounts, or stores credentials. Set the key only in the named environment variable of the process that runs the skill.

## Preference-driven model configuration

`model config` renders a review-only document from **user preference** and **agent-supplied data**:

- `--target`: `harness-global`, `harness-project`, `agent-global`, `agent-project`, or `new-agent` (the last three require `--agent-name`). Targets and typical paths are in `config/config-targets.json`.
- `--models-file`: a JSON list of `{provider, model_id, role}` entries. Roles: `primary`, `small`, `subagent`, `reasoning` — multiple models are supported.
- `--config-file`: optional agent-supplied config, read as **untrusted data** and reviewed for shape differences against the selected adapter.
- `--harness`: any harness ID reported by the agent; no hardcoded CLI list. Unknown harnesses produce a generic review-only fragment with loud warnings.
- `--version`: supplied by the running agent; the engine never detects it via shell commands.
- `--official-sources`: repeatable caller-supplied official URLs, treated as data (never fetched or executed).

Output is a review-only document with exact fragments, official source links, warnings, and `user_action`. The host agent must never write its own config; the user applies changes manually after backup.

## Security boundary

Read `policies/security.md` before enabling network access. The Python gateway is defense in depth, not a complete OS sandbox. For a hard boundary, run the engine with an OS/container egress policy that allows only the reviewed provider/source hosts. Never grant it general shell execution or secret-file access.

## Installation

In this repository, the component source lives at `skills/project-aware-model-recommender/`. The paths below are harness installation locations, not the repository's source directory. This skill follows the cross-agent Agent Skills convention. Copy this folder into the target agent's skill directory:

- Personal/global: `~/.agents/skills/project-aware-model-recommender/`
- Project: `<project>/.agents/skills/project-aware-model-recommender/`

OpenCode reads global skill sources at `~/.config/opencode/skills/`, `~/.claude/skills/`, and `~/.agents/skills/`, plus the corresponding project-level paths. For Claude Code, which does not read `~/.agents/skills/` natively, add a symlink at `~/.claude/skills/project-aware-model-recommender` pointing to `~/.agents/skills/project-aware-model-recommender`.

The skill does not change `opencode.json`, add API keys, install dependencies, or change agent permissions. OpenCode skill discovery is documented at https://opencode.ai/docs/skills/. The Agent Skills format is documented at https://agentskills.io/.

## Known V1 limitations

- F24's public `/v1/models` index is treated as discovery evidence; it does not alone provide an exact direct provider endpoint or key requirements.
- The Free Coding Models project is recorded as a reference/overlap candidate. V1 does not install or import its code; assess its data/API interfaces before choosing any reuse.
- NVIDIA Build, Hugging Face and Google pricing pages are references in V1; no undocumented scraping is attempted.
- OpenClaude and Claude Code have review-only fragment generation via `render-agent`; they do not write active config, and host-native compatibility is not verified. Claude Code cannot be assumed compatible with arbitrary OpenAI-only endpoints.
- Benchmark links are registered, but scores are not scraped. The V1 rank is a transparent evidence/compatibility screen, not a benchmark leaderboard.
- FreeInference records without an exact API model ID are retained for discovery but cannot be recommended as directly configurable routes.
- Project size uses file bytes/4 as an approximation. It is not tokenizer output or live context inspection. Full-project size is an upper-bound hint, not a claim that every file must fit into one request.
- Usage reporting requires user/host-supplied usage events. It does not intercept traffic automatically.
- DNS resolution is checked before a request, but standard-library urllib does not pin the validated IP through TLS. An external egress firewall/proxy remains necessary for high-assurance isolation.

## Development tests

```powershell
py -3 -m unittest discover -s tests -v
```
