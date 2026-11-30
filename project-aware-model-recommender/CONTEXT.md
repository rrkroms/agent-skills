# Development Continuation Context

**Project:** Project-Aware Free Model Recommender  
**Current working version:** `0.1.0`  
**Context last checked:** 2026-11-30  
**Current development stage:** V1 core exists; source coverage, source verification, benchmark ingestion, and host-level integration are still incomplete.

## 1. Why this file exists

This file is the handoff for the coding agent continuing development in this already-extracted project directory. It records the actual stopping point, the next engineering work, important implementation boundaries, and ownership of project information.

The agent must continue directly in this extracted project directory. Treat the files currently present here as the active working tree and make development changes here.

This file is not a replacement for `README.md`, `SKILL.md`, `IMPLEMENTATION-STATUS.md`, policy files, schemas, source configuration, or code. It points to those files and describes what the next development work must do.

## 2. Actual stopping point

The first V1 implementation is present in this directory. It is a standalone OpenCode Agent Skill backed by a deterministic Python standard-library engine.

The current implementation includes:

- Five machine-readable catalogue collectors: FreeInference.dev, F24 SALES `/v1/models`, LLMs.free, OpenRouter's model catalogue, and Models.dev.
- Source-specific normalization and route-evidence merging.
- A fixed-source HTTPS fetcher with compiled host allowlists, redirect refusal, DNS public-address checks, bounded responses, content-type checks, and no ambient proxy use.
- Read-only project metadata profiling and basic agent-marker detection.
- Evidence/compatibility screening, including free-evidence freshness, tool-support metadata, protocol and model-route context checks.
- A local context-budget check and manually supplied usage ledger/quota estimator.
- Minimal inference probes for reviewed provider endpoints, requiring fresh strict-free evidence and explicit request confirmation.
- Review-only OpenCode provider/model JSON fragment generation. It does not edit the active OpenCode configuration.
- OpenCode `SKILL.md` instructions, policy files, schemas, configuration registries, and 27 unit tests.

The current implementation does **not** yet provide complete source coverage, a benchmark leaderboard, full OpenCode runtime/tool-call verification, automatic usage interception, background refresh, OpenClaude/Claude Code adapters, or a local model router. Those are not finished features and must not be described as implemented.

### Baseline checks actually run for this handoff

On 2026-11-30, in this working directory:

- `python -B -m unittest discover -s tests -v` — **27 tests passed**.
- `python -B recommender_cli.py --help` — passed; all current CLI commands were listed.
- `python -B recommender_cli.py sources --help` — passed.
- `VERSION` reads `0.1.0`.
- The project directory itself has no `.git`; it lives inside a Git repository at the workspace root. Do not initialize Git unless the user asks.

Not verified in this environment:

- Live source refresh. Network/DNS access was restricted in the previous build environment; no successful live refresh is claimed here.
- Live inference probes. No API keys or consent for quota-consuming requests were supplied.
- Install method. Installation uses the cross-agent Agent Skills convention: `~/.agents/skills/` plus a Claude Code symlink. No live install verification was performed here.
- End-to-end operation inside a running OpenCode instance. The current OpenCode generator produces a review-only fragment; it is not a full host integration test.

Treat these results as the current handoff baseline. Re-run tests after changes, but do not spend the next development cycle repeatedly reproducing the baseline instead of addressing the unfinished work below.

## 3. Where development must continue next

The next milestone is **source-coverage and evidence-quality completion**. Do not jump to a website, dashboard, autonomous agent, or automatic router. The user approved the portable skill plus deterministic local engine, with OpenCode first.

### Work package 1 — audit and complete source coverage

The source registry currently has both fetchable and reference-only entries. Start by auditing what each source can safely and reliably provide. Use these files as the existing source of truth:

- `config/sources.json`
- `references/source-registry.md`
- `recommender/sources.py`
- `recommender/normalize.py`
- `recommender/security.py`
- `schemas/`

Current machine-fetch collectors:

1. FreeInference.dev — provider/model discovery and free-tier claims.
2. F24 SALES `/v1/models` — model discovery; its public index is not automatically an exact provider route.
3. LLMs.free — provider/offer/model evidence and stated limits.
4. OpenRouter `/api/v1/models` — exact OpenRouter model IDs and catalogue metadata.
5. Models.dev — model/provider metadata, not proof of free access.

Current reference-only or benchmark-reference entries include:

- F24 SALES `litellm-free.yaml` and its importer repository.
- Free Coding Models website and GitHub project.
- Hugging Face Inference Providers documentation.
- NVIDIA Build model catalogue.
- Google Gemini API pricing.
- Artificial Analysis.
- SWE-bench Verified.
- Aider leaderboard.
- Berkeley Function Calling Leaderboard.
- Terminal-Bench.

The approved provider endpoint registry also includes OpenRouter, NVIDIA, Google Gemini, Groq, Cerebras, SambaNova, Z.AI, and Cohere. Provider probe support in `recommender/providers.py` is not the same as a source collector or proof of a free tier.

Required actions:

1. Audit each reference-only source for an official, documented, stable, machine-readable feed or API. Record what it provides, access/usage terms, freshness, limits, and whether it is useful for discovery, route verification, provider limits, or benchmark evidence.
2. Specifically investigate the Free Coding Models project and F24 route YAML because they overlap with this project's route discovery and testing goals. Inspect documentation and data interfaces only. Do not clone/build/install/run their code, scripts, packages, containers, SQL, or browser JavaScript.
3. Investigate whether Hugging Face, NVIDIA Build, Google AI Studio, and benchmark sources have stable documented data interfaces. A web page or JavaScript dashboard is not automatically permission to scrape it.
4. Promote a source from `reference_only` to machine collection only after its exact endpoint, schema, host, update behavior, usage terms, and security implications have been reviewed.
5. For each new collector, add a source-specific parser, normalized evidence fields, malformed/stale/empty-response tests, and a compiled hostname allowlist entry. A URL in `config/sources.json` alone must never authorize a new host.
6. Preserve provenance per field/claim. Never merge records merely because display names look similar. Use exact canonical model identity plus exact provider/model route IDs where available.
7. Keep source claims, official provider terms, API reachability, account-specific free entitlement, and observed usage as separate evidence dimensions.

**Deliverable for this work package:** update the source registry and source-registry reference only for sources that pass review; add tests; update `IMPLEMENTATION-STATUS.md` only after each connector is actually implemented and tested. For rejected/unsupported sources, document the reason they remain reference-only.

### Work package 2 — strengthen free-route verification

The critical product promise is to identify genuinely free model-provider routes, not simply models with a `$0` label.

Before changing the eligibility logic, read `policies/free-tier-policy.md` and inspect:

- `recommender/normalize.py`
- `recommender/ranking.py`
- `recommender/providers.py`
- `tests/test_core.py`

Preserve these distinctions:

- discovered model;
- canonical model identity;
- exact provider route and exact provider model ID;
- source-reported free claim;
- official provider's published free-tier terms;
- third-party unfunded/no-card test claim;
- successful API inference response;
- user's own account eligibility and billing state;
- route availability and quota remaining.

A successful HTTP response does not prove that the user's account is unfunded or that future requests will remain free. Do not claim universal `verified free` when only third-party evidence exists. Keep evidence timestamps and expiry policies explicit. Do not create accounts, attach cards, spend credits, or bypass rate limits to verify a listing.

Add tests for every new evidence path, including stale claims, expired offers, mismatched provider/model IDs, zero-price-but-paid routes, missing account evidence, and unknown limits.

### Work package 3 — complete security verification tests

Read `policies/security.md` and `recommender/security.py` before touching network behavior.

The current security gateway is application-layer defense in depth, not an OS sandbox. Standard-library URL fetching checks DNS before a request but does not pin the validated address through TLS; the DNS rebinding race remains a documented residual risk. Do not describe it as a hardened sandbox.

The policy's threat-test list is broader than the present test suite. Add coverage for at least:

- redirect rejection;
- invalid/missing content type;
- oversized response body;
- malformed JSON and invalid UTF-8;
- timeout and sanitized HTTP errors;
- disallowed URL/host/port/userinfo;
- private, link-local, reserved, and metadata-service address rejection;
- malicious prompt-injection strings preserved only as untrusted data;
- scraped endpoint/base-URL substitution attempts;
- cache/path traversal and unsafe output paths;
- review-file generation not overwriting active agent configuration;
- no subprocess, shell, dynamic code execution, package installation, or external-content execution paths.

Do not widen network access just to make a source work. Strong isolation still requires external OS/container/firewall egress restrictions and host-agent permission controls.

### Work package 4 — benchmark evidence and recommendation quality

The current ranking is a transparent evidence/compatibility screen, not a measured coding leaderboard. Benchmark URLs are references only; benchmark scores are not currently ingested or run.

Before building scoring, read `policies/benchmark-policy.md` and `recommender/ranking.py`.

A benchmark record must preserve, where available:

- benchmark name and version;
- task set/split;
- model name and exact revision;
- provider/route and inference settings;
- agent harness and tool environment;
- sample count;
- score and metric definition;
- run/publication date;
- source URL and methodology;
- whether the score is independently reproduced or imported from a third party.

Do not combine unrelated benchmark scores into one unexplained number. Do not treat model-only benchmark results as provider-route reliability or agent-harness success. Keep model quality, route reliability, latency, free-tier value, and agent compatibility as separate dimensions.

First add a documented benchmark data schema and a small provenance-aware ingestion design. Only implement a collector when a stable public data feed/API is documented and permitted. Do not scrape a dynamic leaderboard without a supported data interface.

### Work package 5 — OpenCode integration validation

OpenCode is the only V1 agent adapter. Read `references/open-code-adapter.md`, `SKILL.md`, `config/agent-compatibility.json`, `recommender/providers.py`, and current OpenCode documentation before modifying it.

Current behavior:

- the project skill is intended for OpenCode;
- provider definitions come from the reviewed `config/providers.json` registry;
- `probe` sends a minimal fixed completion request to a reviewed provider endpoint, only after explicit confirmation and fresh strict-free evidence;
- `render-opencode` writes a separate review-only JSON fragment;
- it does not edit `opencode.json`/`opencode.jsonc` or install API keys;
- a direct Chat Completions response does not prove OpenCode-native tool calling, streaming, images, or agent workflow compatibility.

Next, design and test a safe host-level validation procedure for OpenCode. Verify provider/model discovery, a minimal ordinary response, tool calling, streaming, context metadata and failure behavior using a disposable test project and a user-approved test credential. The first version can be a manual test protocol if a safe, supported OpenCode automation API is not available. Do not launch an agent or alter the user's active configuration silently.

### Work package 6 — later host integrations and usage telemetry

OpenClaude (Gitlawb/OpenClaude) and Anthropic Claude Code are separate hosts. Their future adapter constraints are in `references/future-agent-adapters.md`. Do not implement them until the OpenCode path is tested and the exact target versions/configuration APIs are audited.

The current usage ledger accepts user/host-supplied token usage. It does not intercept API requests. Current context calculations are estimates and cannot inspect the hidden live conversation. Before adding automatic telemetry, establish a supported host plugin/API or documented event interface. Never read private session databases, credentials, `.env` files, or hidden conversation stores to estimate context or usage.

A local router and automatic failover are later-stage features. Do not start them before source quality, route evidence, security tests, and host compatibility are reliable.

## 4. Existing implementation navigation

Use these existing modules; extend them surgically rather than creating duplicate subsystems.

| Responsibility | Existing owner |
|---|---|
| CLI and command orchestration | `recommender/cli.py`, `recommender/__main__.py`, `recommender_cli.py` |
| Machine source registry and refresh orchestration | `config/sources.json`, `recommender/sources.py` |
| Safe HTTP fetching and URL/DNS checks | `recommender/security.py` |
| Feed parsing, route normalization, evidence merge | `recommender/normalize.py` |
| Reviewed inference provider endpoints and OpenCode fragment rendering | `config/providers.json`, `recommender/providers.py` |
| Agent compatibility declarations | `config/agent-compatibility.json` |
| Read-only project and agent profiling | `recommender/project.py` |
| Candidate filtering and ranking | `recommender/ranking.py` |
| Context budget, manual usage ledger, quota assessment | `recommender/usage.py` |
| Data contracts | `schemas/` |
| Security/free-tier/benchmark rules | `policies/` |
| OpenCode and future-agent adapter notes | `references/` |
| Regression tests | `tests/test_core.py` |
| User/agent workflow instructions | `SKILL.md` |
| Installation and CLI usage | `README.md` |
| Verified implementation checklist and limitations | `IMPLEMENTATION-STATUS.md` |

## 5. Source-of-truth and change discipline

Do not copy the contents of existing documentation into this file. Each subject has one owner:

- User-facing setup and commands: `README.md`.
- Runtime skill instructions: `SKILL.md`.
- Actual completed/unfinished feature claims: `IMPLEMENTATION-STATUS.md`.
- Security, free-tier, and benchmark requirements: their respective files in `policies/`.
- Source and provider configuration: `config/`.
- Actual behavior: Python code under `recommender/`.
- Data contracts: `schemas/`.
- Regression expectations: `tests/`.
- Development continuation and next work order: `CONTEXT.md`.

When code and documentation disagree, reproduce actual behavior with tests and report the discrepancy. Do not silently change policy to match an unsafe implementation. Do not mark a feature implemented until code, tests, and relevant live/manual validation support that claim. Update `IMPLEMENTATION-STATUS.md` when a feature state changes; update `README.md` or `SKILL.md` only when their respective user-facing/runtime instructions change.

For each change:

1. Identify the owning code, config, schema, policy, and tests.
2. Read them before editing. Preserve unrelated code and formatting.
3. Implement one focused change at a time.
4. Add regression tests, including negative/security cases.
5. Run the complete test suite and relevant CLI/static checks.
6. Do not run live inference probes or spend quota without explicit user approval.
7. Do not install packages or execute external code. The engine currently targets Python's standard library.
8. Report exact files changed, commands run, test results, live checks not run, and residual risks.

## 6. First assignment to the continuing agent

Proceed with **Work package 1: source-coverage and evidence-quality audit**.

1. Re-read `config/sources.json`, `references/source-registry.md`, and the current collector/parser/security code.
2. Build a source coverage matrix in a new focused reference file (suggested path: `references/source-coverage-audit.md`). For every approved source, record: category, canonical URL, whether there is an official machine-readable endpoint, data available, refresh cadence, free-tier/benchmark evidence value, terms/rate constraints, exact integration status, and remaining uncertainty.
3. Pay special attention to F24 SALES, LLMs.free, FreeInference, Free Coding Models, OpenRouter, Models.dev, Hugging Face, NVIDIA Build, Google AI Studio, Artificial Analysis, SWE-bench, Aider, BFCL, and Terminal-Bench.
4. Distinguish a website that lists models from an API that can be safely consumed. Distinguish a model catalogue from an exact provider route. Distinguish benchmark scores from provider runtime measurements.
5. Recommend the next 1–3 source integrations based on reliable public machine-readable data and meaningful incremental value. Do not add a source just to increase the source count.
6. Do not broaden the allowlist or implement a collector until the endpoint and schema have been reviewed. Do not download or execute external repositories, scripts, packages, or browser code.
7. Report findings and proposed code/test changes. Then implement the highest-value reviewed connector only if the public interface and security conditions are sufficiently established; otherwise keep it reference-only and explain why.

Do not start a dashboard, public website, autonomous agent, local router, OpenClaude adapter, or Claude Code adapter in this assignment. Those are later scope items.
