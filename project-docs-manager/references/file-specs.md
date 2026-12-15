# Required content per file

Contents: 1 How to use this file · 2 The entries (in catalog order)

## 1. How to use this file

Open only the entry of the file you are writing. Each entry lists what the file must contain. It is a minimum: add more when the project has more.

- The structure comes from the Diátaxis skeleton for the file's type (`diataxis.md` section 4). The entry says what goes into the sections. Some files use a variant skeleton instead of their type's default one; `diataxis.md` section 4 says which.
- Numbers such as the number of states, steps, or fields are never fixed. Document what the project has (evidence), or what the user described. Anything not backed by the project gets a tag (`writing-standards.md` section 1).
- "Owns blocks" lists copy-block ids this file must mark with `def:` markers because other files copy them (`writing-standards.md` section 2). Ids use lowercase letters, digits, dots, and hyphens.
- "Pseudocode" lists the algorithms that need pseudocode in section 4 of a Reference file (`writing-standards.md` section 5).
- "Forbidden" gives examples for the Forbidden section.

## 2. The entries

### GLOSSARY.md (Reference)
Contains: a table with the columns `Term | Definition | Is NOT | Avoid | Related`, grouped by category or in alphabetical order. Every term that appears in two or more files is listed. "Avoid" lists synonyms that other docs must not use (the check script searches for them; write `-` if none). Write the file first with the core terms, then sweep it again before the index (Step 6).
Forbidden: two names for one thing; defining a term with itself.

### PROJECT_SPEC.md (Explanation)
Contains: what the project is and is not, who uses it, every requirement with an ID (REQ-001), a one-line description, and the rationale; non-goals; a success-criteria checklist; the alternatives considered for the project's overall scope and a worked example of the success criteria applied to one real use case.
Forbidden: design detail (ARCHITECTURE owns it); requirements without IDs.

### IDENTITY_MODEL.md (Reference)
Contains: every entity with a field table (name, type, required, default); relationships with cardinality; a text diagram of the relationships; ownership rules (who creates, who deletes); ID rules and formats.
Owns blocks: `<entity>-fields`, `id-rules`.
Forbidden: one ID field with two meanings; confusing two entity types.

### ARCHITECTURE.md (Explanation)
Contains: a layered component diagram in text; for each component its purpose, inputs, outputs, dependencies, and state; dependency rules; the data-flow story from input to output told in prose next to the diagram; fault boundaries; alternatives considered and their trade-offs; one worked example that follows a real request or job through every component; extension points; a suggested stack (non-binding, per `writing-standards.md` section 9).
Forbidden: numbered instructions to the reader; per-request pipeline steps (REQUEST_LIFECYCLE owns them).

### STATE_MACHINES.md (Reference)
Contains: for every entity with a lifecycle, a state table (state, meaning, terminal?, entry condition, accepts new work?, recovery) and a transition table (from, event, guard, to, actions, who causes it). Every state is reachable and has an exit or is terminal.
Owns blocks: `<entity>-states`, `<entity>-transitions`.
Pseudocode: the transition function for each entity.
Forbidden: a transition that is not in the table; a state without an entry condition.

### DATA_CONTRACTS.md (Reference)
Contains: every payload and value object with typed fields (type, nullable, default, constraints); every request and response shape; enums with all values; the config schema types.
Owns blocks: `<payload>-shape`, `enum-<name>`.
Forbidden: a field without a type; an enum that is used but not listed.

### CAPABILITIES.md (Reference)
Contains: each capability with a description, the entities it applies to, its default, and how it is checked at runtime; the negotiation rules; an empty matrix template that PROVIDER_CAPABILITY_MATRIX fills in.
Owns blocks: `capability-list`.
Pseudocode: capability negotiation.
Forbidden: assuming a capability without evidence.

### API_SPEC.md (Reference)
Contains: every endpoint, command, or public function with full request and response shapes and examples; the streaming format if there is one; error codes with their protocol mapping; auth; rate limiting; idempotency; the continuity contract (what a client can rely on across retries); a suggested stack (non-binding, per `writing-standards.md` section 9). For a library: every exported symbol with signature, parameters, return value, and errors.
Pseudocode: request validation and routing, if not trivial.
Forbidden: a status or exit code that is not documented; shapes that differ from DATA_CONTRACTS.

### MODEL_REGISTRY.md (Reference)
Contains: the model ID format with a grammar (BNF); the registry data structure; validation rules; discovery; deprecation.
Owns blocks: `model-id-format`.
Pseudocode: model resolution.
Forbidden: repeating the ID format in prose elsewhere without copy markers.

### OPENAI_COMPATIBILITY.md (Reference)
Contains: request translation rules; response translation rules; a feature mapping table (supported, partial, unsupported); capability advertisement; known incompatibilities; extensions that go beyond the OpenAI API.
Pseudocode: request and response translation.
Forbidden: claiming full compatibility; deviations that are not listed.

### PROVIDER_ADAPTER_SPEC.md (Reference)
Contains: the adapter interface in the project's language (or neutral signatures); all types; the adapter lifecycle phases; error handling and error mapping; extension points (how a new adapter is added and registered); a comparison of adapter kinds when there are several.
Pseudocode: the lifecycle driver.
Forbidden: provider-specific behavior inside the shared interface.

### PROVIDER_CAPABILITY_MATRIX.md (Reference)
Contains: the capabilities-by-provider table with the values `yes`, `partial`, `no`, `unknown`; per-provider detail tables; the version of the matrix; an update policy (which change triggers an edit).
Forbidden: filling a cell without evidence (write `unknown`).

### BROWSER_RUNTIME.md (Reference)
Contains: how the browser or automation runtime is launched; profiles and isolation; pooling; health checks; crash and hang recovery; cleanup; resource use; a suggested stack (non-binding, per `writing-standards.md` section 9).
Pseudocode: health check and recovery.
Forbidden: undocumented state shared between runs.

### ACCOUNT_MANAGER.md (Reference)
Contains: the account state table (a copy of the block from STATE_MACHINES); configuration; health monitoring; limit tracking; the selection policy; failover; credential and auth management.
Pseudocode: health check; account selection.
Forbidden: real credentials in examples.

### SESSION_MANAGER.md (Reference)
Contains: the session state table (a copy); creation; reuse rules; concurrency; idle timeout; recovery; allocation.
Pseudocode: session allocation.
Forbidden: a session shared between owners without a stated rule.

### TASK_LIFECYCLE.md (Reference)
Contains: the task state table (a copy); creation; the continuation contract; recovery; completion; cancellation.
Pseudocode: continuation and recovery.
Forbidden: a task that can end in two terminal states at once.

### TASK_SCHEDULER.md (Reference)
Contains: the deterministic decision order as a table (rank, rule, outcome); admission control; selection; queueing and backpressure; dispatch; failure handling; a suggested stack (non-binding, per `writing-standards.md` section 9).
Pseudocode: admission and selection.
Forbidden: writing "Step 1 ... Step N" (use the table of ranks instead).

### REQUEST_LIFECYCLE.md (Reference)
Contains: the request state table (a copy); the processing pipeline; idempotency; linkage to tasks or sessions; cancellation; timeout classes.
Pseudocode: the pipeline driver.
Forbidden: a timeout without a stated class and value.

### TOOL_CALLING.md (Reference)
Contains: the multi-round flow; how identity is preserved across rounds; parallel tool calls; error handling; the capability check.
Pseudocode: the execution loop.
Forbidden: executing a tool call whose schema failed validation.

### STREAMING.md (Reference)
Contains: the event format (for example SSE); the streaming flow; tool-call streaming; idle timeout; client disconnect; errors in the middle of a stream; usage tracking; a suggested stack (non-binding, per `writing-standards.md` section 9).
Pseudocode: chunk assembly.
Forbidden: sending data after the terminal event.

### RESOURCE_MANAGEMENT.md (Reference)
Contains: resource categories; configurable limits; the backpressure mechanism; monitoring; queue management; worker tracking; a suggested stack (non-binding, per `writing-standards.md` section 9).
Pseudocode: monitoring and load shedding.
Forbidden: a limit without a default and an enforcement point.

### DATABASE_SCHEMA.md (Reference)
Contains: every table or collection with columns, types, constraints, and indexes; the migration strategy; restart recovery; a suggested stack (non-binding, per `writing-standards.md` section 9).
Pseudocode: restart recovery.
Forbidden: a column that no entity in IDENTITY_MODEL explains.

### ERRORS_AND_RECOVERY.md (Reference)
Contains: error categories; an error-code table (code, cause, retryable, retry-after, new session?, switch account?); handling of unknown outcomes; cancellation types; recovery flows; the circuit breaker.
Owns blocks: `error-codes`.
Pseudocode: the retry decision.
Forbidden: retrying an operation whose outcome is unknown without a stated rule.

### SECURITY.md (Reference)
Contains: a catalog of controls by area: authentication, authorization, data protection, network, providers, content, browser, API, secrets management, audit. State each control as a fact about the system: what is enforced and where. Reasons for the choices go to DECISIONS.
Forbidden: opinions phrased as recommendations; real secrets.

### PRIVACY.md (Reference)
Contains: data collected and data not collected; content-logging controls; retention periods; deletion; access control; data sent to providers; browser data; the configuration switches that change these.
Forbidden: a retention period without a value.

### OBSERVABILITY.md (Reference)
Contains: the structured log schema (levels, fields); metric definitions (name, type, labels); traces; events; the correlation model; alerting rules.
Forbidden: a metric without a unit or labels.

### DASHBOARD_SPEC.md (Reference)
Contains: every page with its data fields, filters, charts, and real-time updates; the components used; auth; a suggested stack (non-binding, per `writing-standards.md` section 9).
Forbidden: a chart without a named data source.

### CONFIGURATION.md (Reference)
Contains: every option (type, default, validation, environment override); which errors are critical and which are not; a minimal and a production example.
Forbidden: an option without a default or a "required" mark.

### ENV.md (Reference)
Contains: every environment variable: name, type, default, required, effect, example (use placeholders for secrets).
Forbidden: real values for secrets.

### STRUCTURE.md (Reference)
Contains: the complete source tree with the role of each directory and key file; dependency-direction rules; boundaries for provider-specific or feature-specific code; where shared types live; what runtime data is excluded; the test layout; naming conventions; where new code goes.
Forbidden: a directory with no stated role.

### TESTING.md (How-to)
Contains: how to run the tests; the strategy for unit, integration, end-to-end, and architecture-compliance tests; the mocking approach; coverage requirements; test naming; fixtures; performance and security tests; CI.
Forbidden: a command that does not work as written.

### IMPLEMENTATION_GUIDE.md (How-to)
Contains: the build order as phases, derived from the dependencies between the docs; deliverables and verification for each phase; integration rules; dependency injection; the error-handling strategy.
Forbidden: a step that needs something a later phase creates.

### ARCHITECTURE_CHECKLIST.md (How-to)
Contains: verifiable yes/no items grouped by area (API compliance, identity, state machines, security, database, observability, resources, and so on). Each item names the doc that defines it. A sign-off table at the end.
Forbidden: an item that cannot be checked by reading code or running a command.

### DECISIONS.md (Explanation)
Contains: one record per decision: ID, title, date, status, context, decision, rationale, consequences, alternatives considered, and a worked example when one clarifies the decision.
Forbidden: a decision without alternatives considered.

### ROADMAP.md (Explanation)
Contains: phases with milestones and success criteria; future enhancements; what is out of scope for now.
Forbidden: dates or milestones that the project does not state (tag them `[PROPOSED]`); a step-by-step build guide (IMPLEMENTATION_GUIDE owns that).

### DEVELOPMENT.md (How-to)
Contains: prerequisites; setup; a pointer to STRUCTURE; development commands; recipes (adding a provider, route, or module; database migrations); testing; code style; debugging.
Forbidden: a command that does not work as written.

### GETTING_STARTED.md (Tutorial)
Contains: one path from zero to a first working result, with the expected output after every step and at most one sentence of explanation per step. Every command must work as written.
Forbidden: options, alternatives, and design rationale.

### AGENTS.md (How-to)
Contains: rules for AI coding agents. The "Steps" section is the workflow for every task (read the docs, plan, change, test, update the docs). Add sections for each rule group: what to read first, identity rules, architecture rules, state-machine rules, error handling, testing requirements, documentation rules, security rules, file locations, forbidden actions.
Forbidden: rules that contradict a spec; rules with no reason given; a command that belongs to the docs generator rather than the project.

### CONTEXT.md (Explanation)
Contains: a compact digest: project identity, one text architecture diagram, the core abstraction chain, an identity-model summary, key behaviors, and a reading order (which docs to read for which task). It adds no new facts: every statement must appear in the file that owns it.
Forbidden: a fact that is not in an owner file; alternatives considered or a worked example (CONTEXT uses the light Explanation skeleton — it summarizes, it does not argue).

### README.md (Explanation)
Contains: what the project is and why it exists (Overview); a short bullet list of what it does (Features); a 5-line Quick start that points to GETTING_STARTED.md (or to DEVELOPMENT.md when there is no tutorial) rather than repeating its steps; links to the docs index with its real path (for example `docs/00_DOCS_INDEX.md`) and any doc a new reader should see first (Documentation). README uses its own skeleton, not the generic Explanation one (`diataxis.md` section 4).
Forbidden: full setup steps (GETTING_STARTED owns them); spec tables; alternatives considered or a worked example.

### 00_DOCS_INDEX.md (Reference)
Contains: every existing doc with its Diátaxis type and a one-line purpose; a suggested reading order for small models; a "question to file" lookup table. List only files that exist. Write it last, after the glossary sweep. Links are relative to the index file: `../README.md` for the root README, and bare names for files in the same folder.
Forbidden: listing a file that does not exist.
