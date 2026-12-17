# Catalog of docs

Contents: 1 How to read this table · 2 The catalog · 3 Extras

## 1. How to read this table

- **Type** is the Diátaxis type: Tutorial, How-to, Reference, or Explanation. It is fixed for every catalog file (definitions: `diataxis.md`).
- **Batch** is the writing order, 1 first and 10 last. A file may use only definitions from earlier batches or from itself. The index is last because it lists what exists. CONTEXT is in batch 9 because it summarizes the specs.
- **Recommended when** uses the profile keys from `audit-procedure.md` section 2. `= yes/planned` means the key is `yes` or `planned`. "Always" means Recommended for every project. The trigger is a default: override it only with cited evidence.
- **Category** is the folder used only when the profile says `layout: categorized` (`audit-procedure.md` section 2). A folder name means `<docs folder>/<category>/<FILE>.md`. `root` means the repository root (`README.md`, `AGENTS.md`); `index` means the docs-folder root (`00_DOCS_INDEX.md`). With `layout: flat` (the default) this column is ignored: every managed doc sits directly in `<docs folder>/`. Category folders and their scope: `foundation` (what the project is and the words it uses), `architecture` (how it is designed and why), `api` (public interfaces and provider contracts), `lifecycle` (objects with states or long lives), `workflows` (cross-cutting behavior), `infrastructure` (data, errors, security, privacy, observability, runtime), `operations` (running and configuring the system), `implementation` (building, testing, maintaining), `extras` (the fallback for extras).
- **Owns; does NOT own** names the single source of truth for a fact. The owner holds the original. Any other file that needs the fact holds a copy inside copy markers (`writing-standards.md` section 2). Names in this column are catalog names without `.md`.
- Catalog names are fixed identifiers. A project may use another filename for a file (an alias, `modes.md` section 5). The report, the plan, and this catalog still use the catalog name.
- The rows are sorted by batch. That order is also the row order of the report table.
- **Batches 1 to 10 live in `<docs folder>`**; `README.md` and `AGENTS.md` live at the repository root. See `diataxis.md` section 6 for the layout rule.

## 2. The catalog

| # | File | Type | Batch | Category | Recommended when | Owns; does NOT own |
|---|------|------|-------|----------|------------------|--------------------|
| 1 | GLOSSARY.md | Reference | 1 | foundation | Always | Owns: term definitions, "is NOT" and "avoid" words. Not: entity fields (IDENTITY_MODEL) |
| 2 | PROJECT_SPEC.md | Explanation | 1 | foundation | Always | Owns: goals, non-goals, requirement IDs, success criteria. Not: design (ARCHITECTURE), schedule (ROADMAP) |
| 3 | IDENTITY_MODEL.md | Reference | 1 | foundation | entities = yes/planned | Owns: entities, ID formats, relationships, ownership. Not: wire payloads (DATA_CONTRACTS), states (STATE_MACHINES) |
| 4 | ARCHITECTURE.md | Explanation | 2 | architecture | Always | Owns: components, boundaries, data-flow story, trade-offs, fault boundaries. Not: file tree (STRUCTURE), per-request pipeline (REQUEST_LIFECYCLE) |
| 5 | STATE_MACHINES.md | Reference | 2 | architecture | stateful_entities = yes/planned | Owns: every state table and transition table. Not: behavior around the states (lifecycle files) |
| 6 | DATA_CONTRACTS.md | Reference | 2 | architecture | exposes_api or entities = yes/planned, or a config schema exists | Owns: payload shapes, value objects, enums, config schema types. Not: endpoint list (API_SPEC), entity ownership (IDENTITY_MODEL) |
| 7 | CAPABILITIES.md | Reference | 2 | architecture | capability_flags = yes/planned | Owns: capability vocabulary, defaults, negotiation rules. Not: support per provider (PROVIDER_CAPABILITY_MATRIX) |
| 8 | API_SPEC.md | Reference | 3 | api | exposes_api = yes/planned, or project_type = library or cli | Owns: endpoints, commands, or public functions, protocol status mapping, auth, limits. Not: error meaning and retry (ERRORS_AND_RECOVERY), payload types (DATA_CONTRACTS) |
| 9 | MODEL_REGISTRY.md | Reference | 3 | api | providers = multi/adapters, or a model list exists | Owns: model ID format, registry, resolution, deprecation. Not: capability support (PROVIDER_CAPABILITY_MATRIX) |
| 10 | OPENAI_COMPATIBILITY.md | Reference | 3 | api | openai_style = yes/planned | Owns: translation rules, supported/partial/unsupported table, deviations. Not: the native API (API_SPEC) |
| 11 | PROVIDER_ADAPTER_SPEC.md | Reference | 4 | api | providers = multi/adapters | Owns: adapter interface, adapter lifecycle, error mapping, extension points. Not: which provider supports what (PROVIDER_CAPABILITY_MATRIX) |
| 12 | PROVIDER_CAPABILITY_MATRIX.md | Reference | 4 | api | providers = multi/adapters and capability_flags = yes/planned | Owns: capabilities by provider table, per-provider detail, update policy. Not: capability definitions (CAPABILITIES) |
| 13 | BROWSER_RUNTIME.md | Reference | 4 | infrastructure | browser_automation = yes/planned | Owns: launch, pooling, isolation, health checks, and crash recovery of the browser or automation runtime. Not: generic limits (RESOURCE_MANAGEMENT) |
| 14 | ACCOUNT_MANAGER.md | Reference | 5 | lifecycle | multi_account = yes/planned | Owns: account storage, selection policy, rotation, health, limits, failover. Not: state tables (STATE_MACHINES) |
| 15 | SESSION_MANAGER.md | Reference | 5 | lifecycle | sessions = yes/planned | Owns: session creation, reuse, expiry, concurrency, recovery. Not: state tables (STATE_MACHINES) |
| 16 | TASK_LIFECYCLE.md | Reference | 5 | lifecycle | scheduler = yes/planned, or tasks have states | Owns: task creation, continuation, cancellation, completion. Not: scheduling order (TASK_SCHEDULER), state tables (STATE_MACHINES) |
| 17 | TASK_SCHEDULER.md | Reference | 5 | lifecycle | scheduler = yes/planned | Owns: queueing, priority, admission, dispatch order, failure handling. Not: task states (STATE_MACHINES) |
| 18 | REQUEST_LIFECYCLE.md | Reference | 5 | lifecycle | exposes_api = yes/planned | Owns: the path of one request (pipeline, timeouts, idempotency, cancellation). Not: endpoint shapes (API_SPEC) |
| 19 | TOOL_CALLING.md | Reference | 6 | workflows | tool_calling = yes/planned | Owns: tool-call schema, execution loop, parallel calls, errors. Not: stream framing (STREAMING) |
| 20 | STREAMING.md | Reference | 6 | workflows | streaming = yes/planned | Owns: framing, chunk format, ordering, backpressure, cancel, mid-stream errors. Not: tool semantics (TOOL_CALLING) |
| 21 | RESOURCE_MANAGEMENT.md | Reference | 6 | workflows | pool, limit, or cleanup code exists | Owns: pools, limits, quotas, backpressure, cleanup. Not: browser specifics (BROWSER_RUNTIME) |
| 22 | DATABASE_SCHEMA.md | Reference | 6 | infrastructure | database is not none | Owns: tables or collections, columns, constraints, indexes, migrations, restart recovery. Not: domain meaning (IDENTITY_MODEL) |
| 23 | ERRORS_AND_RECOVERY.md | Reference | 6 | infrastructure | project_type = api_service or app, or error-handling code exists | Owns: error categories and codes, retry semantics, recovery flows. Not: protocol status mapping (API_SPEC) |
| 24 | SECURITY.md | Reference | 7 | infrastructure | project_type = api_service, or sensitive_data = yes | Owns: security controls (authentication, authorization, data protection, network, secrets, audit). Not: privacy retention (PRIVACY), reasons for choices (DECISIONS) |
| 25 | PRIVACY.md | Reference | 7 | infrastructure | sensitive_data = yes | Owns: data collected and not collected, retention, deletion, logging controls. Not: security controls (SECURITY) |
| 26 | OBSERVABILITY.md | Reference | 7 | infrastructure | observability = yes/planned, or deployment = yes | Owns: log schema, metrics, traces, events, correlation IDs, alert rules. Not: dashboard screens (DASHBOARD_SPEC) |
| 27 | DASHBOARD_SPEC.md | Reference | 7 | operations | dashboard = yes/planned | Owns: pages, fields, filters, charts, refresh. Not: metric definitions (OBSERVABILITY) |
| 28 | CONFIGURATION.md | Reference | 7 | operations | config = files or both | Owns: config file options, defaults, validation, precedence. Not: environment variables (ENV) |
| 29 | ENV.md | Reference | 7 | operations | config = env or both | Owns: environment variables. Not: config files (CONFIGURATION) |
| 30 | STRUCTURE.md | Reference | 7 | implementation | Always | Owns: source tree, dependency direction, naming conventions. Not: component design (ARCHITECTURE) |
| 31 | TESTING.md | How-to | 8 | implementation | tests = some or ci; else Optional | Owns: how to run and write tests, mocks, fixtures, CI. Not: acceptance items (ARCHITECTURE_CHECKLIST) |
| 32 | IMPLEMENTATION_GUIDE.md | How-to | 8 | implementation | source_code = no or partial; else Optional | Owns: build order with per-phase deliverables and verification. Not: why and when (ROADMAP) |
| 33 | ARCHITECTURE_CHECKLIST.md | How-to | 8 | implementation | ARCHITECTURE is Recommended and project_type = api_service, app, or framework; else Optional | Owns: verifiable acceptance items, sign-off table. Not: definitions (the owner files) |
| 34 | DECISIONS.md | Explanation | 8 | architecture | ADR files exist or notable trade-offs are visible; else Optional | Owns: decision records (the why). Not: current-state specs (the owner files) |
| 35 | ROADMAP.md | Explanation | 8 | implementation | roadmap or TODO evidence exists; else Optional | Owns: planned work, milestones, success criteria. Not: build steps (IMPLEMENTATION_GUIDE) |
| 36 | DEVELOPMENT.md | How-to | 9 | implementation | Always | Owns: dev setup, commands, task recipes (adding X, migrations), debugging. Not: first-run tutorial (GETTING_STARTED) |
| 37 | GETTING_STARTED.md | Tutorial | 9 | operations | runnable = yes/planned | Owns: one guaranteed path to a first working result. Not: options or theory |
| 38 | AGENTS.md | How-to | 9 | root | Always | Owns: rules for AI coding agents (commands, conventions, forbidden actions, file locations). Not: project overview (CONTEXT) |
| 39 | CONTEXT.md | Explanation | 9 | foundation | 10 or more other files are Recommended (score this row last); else Optional | Owns: nothing new; a compact digest for AI agents (identity, one diagram, key behaviors, reading order). Not: new facts |
| 40 | README.md | Explanation | 9 | root | Always | Owns: what and why, status, key features, links. Not: quickstart steps (GETTING_STARTED), specs (the owner files) |
| 41 | 00_DOCS_INDEX.md | Reference | 10 | index | Always | Owns: file list with types, reading order, question-to-file lookup. Not: content |

## 3. Extras (not in the catalog)

Add an extra file only when project evidence requires it. Maximum 6 extras. Each needs a name, a Diátaxis type, an evidence path, and a one-line purpose. Extras are written in batch 9, after the catalog files of batches 1 to 8.

| Evidence found | Extra to propose | Type | Category |
|---|---|---|---|
| Dockerfile, compose file, k8s manifests, or a deploy step in CI | DEPLOYMENT.md | How-to | operations |
| An interface, base class, registry, or plugin folder for adapters, models, tools, or handlers | HOWTO_ADD_<COMPONENT>.md (one per component, maximum 3) | How-to | implementation |

Any other extra needs its own cited evidence. If you cannot cite a path, do not propose it. An extra that is not in this table gets Category `extras`, so in categorized layout it is written to `<docs folder>/extras/`.
