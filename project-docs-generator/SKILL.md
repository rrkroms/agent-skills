---
name: project-docs-generator
description: >
  Generates comprehensive project documentation using the Diátaxis framework
  (Tutorials + How-to Guides + Reference + Explanation). Works for ANY project
  type with or without source code, with or without existing docs. Produces
  38+ markdown files with maximum inline detail so any coding model can build
  the project without guessing. Use when: user asks to generate docs, create
  documentation, document a project, write project specs, or improve existing
  documentation.
---

# Project Documentation Generator

> Universal skill for generating comprehensive, Diátaxis-compliant project documentation.
> Works for any project: libraries, CLIs, web apps, APIs, frameworks, games, infrastructure, AI systems.

---

## REQUIRED SKILLS

Before generating documentation, load these skills if available:

| Skill | Source | Install Command |
|-------|--------|-----------------|
| documentation-writer | anthropics/skills | npx skills add anthropics/skills/documentation-writer |
| find-skills | vercel-labs/skills | npx skills add vercel-labs/skills/find-skills |

Skill hubs for manual discovery:
- https://skills.sh - Agent Skills Directory
- https://github.com/anthropics/skills - Anthropic official skills (177K+ stars)

If skills are not available, this SKILL.md contains all needed Diátaxis instructions as fallback.

---

## PHASE 1: PROJECT ANALYSIS

Before generating any file, you MUST thoroughly understand the project. Read everything available.

### Step 1.1: Read Repository Structure

Action: Glob for all files in the repository
Pattern: **/* (excluding node_modules, .git, tmp/, dist/, build/)
Purpose: Understand project layout, size, and structure

### Step 1.2: Read Configuration Files

Check for and read these files (first match wins per category):

| Category | Files to Check (in order) |
|----------|--------------------------|
| JavaScript/TypeScript | package.json, tsconfig.json, deno.json |
| Python | pyproject.toml, setup.py, requirements.txt, Pipfile |
| Rust | Cargo.toml, Cargo.lock |
| Go | go.mod, go.sum |
| Java/Kotlin | pom.xml, build.gradle, build.gradle.kts |
| Ruby | Gemfile, *.gemspec |
| PHP | composer.json |
| .NET | *.csproj, *.sln |
| Docker | Dockerfile, docker-compose.yml |
| CI/CD | .github/workflows/*.yml, .gitlab-ci.yml |
| Config | config.yaml, config.json, .env.example |

### Step 1.3: Read Existing Documentation

Action: Glob for all *.md files
Read: Every markdown file found
Purpose: Understand what is already documented, what is missing, quality level

### Step 1.4: Read Source Entry Points

Action: Read the main entry point file(s)
Examples: src/index.ts, src/main.py, lib/main.go
Purpose: Understand the project purpose, exports, public API

### Step 1.5: Infer Project Properties

From the data gathered, determine:

| Property | How to Infer |
|----------|-------------|
| Project name | From package.json name, Cargo.toml name, README heading, or directory name |
| Project type | library, CLI, web-app, API, framework, game, AI-system, infrastructure, monorepo |
| Primary language | From file extensions, config files |
| Architecture pattern | MVC, layered, event-driven, microservices, monolith, plugin-based |
| Key entities | Main domain objects (User, Order, Document, Connection, etc.) |
| Public API | Endpoints, CLI commands, exported functions, UI screens |
| Data flow | Input then Processing then Output |
| External integrations | Databases, APIs, browsers, file systems, message queues |
| Tech stack | Frameworks, libraries, tools used |
| Existing docs quality | none, minimal, partial, complete |

### Step 1.6: Determine File Set

Based on project type, determine which of the 38 template files apply and what adaptations are needed.

Adaptation rules:
- Rename template files to match project entities
  Example: PROVIDER_ADAPTER_SPEC becomes PLUGIN_INTERFACE_SPEC for plugin-based projects
- Skip files that do not apply
  Example: BROWSER_HEALTH for a CLI tool
- Add project-specific files if needed
  Example: CLI_COMMANDS.md for a CLI tool
- Always maintain Diátaxis quadrant purity

---

## PHASE 2: DIATAXIS FRAMEWORK (MANDATORY)

Every generated file MUST follow the Diátaxis framework. This is non-negotiable.

### The Four Quadrants

| Quadrant | Symbol | User State | Purpose | Content Pattern |
|----------|--------|------------|---------|-----------------|
| Tutorial | T | Learning | Teach me, guide me to a successful outcome | Sequential steps, assumes nothing, builds incrementally |
| How-to Guide | H | Doing | Help me solve a specific problem | Problem to Solution steps, assumes prior knowledge |
| Reference | R | Looking up | Give me the exact facts | Definitions, specs, tables, code signatures, neutral |
| Explanation | E | Understanding | Help me understand why | Rationale, context, trade-offs, design philosophy |

### Diátaxis Rules (MANDATORY)

1. Every file MUST have exactly ONE Diátaxis quadrant tag.
2. A file MUST NOT serve two quadrants simultaneously.
3. If a file needs two quadrants, split it into two files.
4. Reference files: definitions, specs, tables, code signatures, state machines. NO "why". NO steps.
5. How-to files: numbered steps, prerequisites, expected outcomes. Assumes knowledge.
6. Tutorial files: sequential lessons, assumes nothing, builds from zero.
7. Explanation files: rationale, context, trade-offs, "why" decisions. NO steps.
8. The consistency scan MUST verify quadrant purity.

### Quadrant Detection Rules

For each file, determine its quadrant by asking:

  Q1: Does it teach a beginner from zero? = TUTORIAL
  Q2: Does it solve a specific "how do I" problem? = HOW-TO
  Q3: Does it describe what exists (neutral, factual)? = REFERENCE
  Q4: Does it explain why things are this way? = EXPLANATION

If the answer to multiple questions is "yes", the file is MIXED and must be split.

---

## PHASE 3: FILE REGISTRY (38 Core Files)

These are the 38 canonical documentation files. Each has a Diátaxis quadrant, purpose, and required content.

### Foundation (3 files)

| # | File | Quadrant | Purpose |
|---|------|----------|---------|
| 1 | 00_DOCS_INDEX.md | R | Navigation map for all docs |
| 2 | GLOSSARY.md | R | Canonical terminology |
| 3 | IDENTITY_MODEL.md | R | Entity definitions and relationships |

### Core Specification (7 files)

| # | File | Quadrant | Purpose |
|---|------|----------|---------|
| 4 | CONTEXT.md | E | Compact context for AI agents |
| 5 | PROJECT_SPEC.md | E | Requirements and non-negotiables |
| 6 | ARCHITECTURE.md | E | System boundaries and components |
| 7 | STATE_MACHINES.md | R | All lifecycle states |
| 8 | DATA_CONTRACTS.md | R | Field-level payloads |
| 9 | CAPABILITIES.md | R | Capability vocabulary |
| 10 | DECISIONS.md | E | Architecture decisions |

### API and Model Layer (3 files)

| # | File | Quadrant | Purpose |
|---|------|----------|---------|
| 11 | API_SPEC.md | R | Public HTTP contract |
| 12 | MODEL_REGISTRY.md | R | Model identifiers and resolution |
| 13 | OPENAI_COMPATIBILITY.md | R | Compatibility translation |

### Provider/Adapter Layer (2 files)

| # | File | Quadrant | Purpose |
|---|------|----------|---------|
| 14 | PROVIDER_ADAPTER_SPEC.md | R | Adapter interface |
| 15 | PROVIDER_CAPABILITY_MATRIX.md | R | Capability truth table |

### Lifecycle Layer (5 files)

| # | File | Quadrant | Purpose |
|---|------|----------|---------|
| 16 | ACCOUNT_MANAGER.md | R | Account lifecycle |
| 17 | SESSION_MANAGER.md | R | Session lifecycle |
| 18 | TASK_LIFECYCLE.md | R | Task lifecycle |
| 19 | TASK_SCHEDULER.md | R | Scheduling and admission |
| 20 | REQUEST_LIFECYCLE.md | R | Request lifecycle |

### Workflow (2 files)

| # | File | Quadrant | Purpose |
|---|------|----------|---------|
| 21 | TOOL_CALLING.md | R | Tool workflow |
| 22 | STREAMING.md | R | Streaming workflow |

### Infrastructure (3 files)

| # | File | Quadrant | Purpose |
|---|------|----------|---------|
| 23 | RESOURCE_MANAGEMENT.md | R | Capacity and backpressure |
| 24 | DATABASE_SCHEMA.md | R | Persistence model |
| 25 | ERRORS_AND_RECOVERY.md | R | Failure and retry semantics |

### Operational (3 files)

| # | File | Quadrant | Purpose |
|---|------|----------|---------|
| 26 | SECURITY.md | R | Security controls |
| 27 | PRIVACY.md | R | Data handling |
| 28 | OBSERVABILITY.md | R | Telemetry |

### UI and Configuration (3 files)

| # | File | Quadrant | Purpose |
|---|------|----------|---------|
| 29 | DASHBOARD_SPEC.md | R | Operator UI |
| 30 | CONFIGURATION.md | R | Config reference |
| 31 | STRUCTURE.md | R | Repository layout |

### Implementation (4 files)

| # | File | Quadrant | Purpose |
|---|------|----------|---------|
| 32 | TESTING.md | H | Verification strategy |
| 33 | IMPLEMENTATION_GUIDE.md | H | Build order |
| 34 | ARCHITECTURE_CHECKLIST.md | H | Acceptance checklist |
| 35 | ROADMAP.md | E | Delivery plan |

### Introduction and Operations (3 files)

| # | File | Quadrant | Purpose |
|---|------|----------|---------|
| 36 | README.md | T | Human-facing intro |
| 37 | DEVELOPMENT.md | T | Developer guide |
| 38 | AGENTS.md | H | Coding agent rules |

### Required Content Per File

**00_DOCS_INDEX.md (R):** File list with Diátaxis tags, reading order for small models, quick lookup table mapping questions to files.

**GLOSSARY.md (R):** Every term with definition, properties, what it is NOT (anti-definition), related terms. Alphabetical or grouped by category.

**IDENTITY_MODEL.md (R):** All entities with field tables (name, type, required, default), all relationships with cardinality, ASCII relationship diagram, ownership rules, ID generation rules.

**CONTEXT.md (E):** Project identity, single ASCII architecture diagram, core abstraction chain, identity model summary, model ID format, key behaviors, reading order, quick reference.

**PROJECT_SPEC.md (E):** Every requirement with ID (REQ-001 etc), description, rationale. What the project is NOT. Success criteria checklist.

**ARCHITECTURE.md (E):** 5-layer ASCII component diagram, component responsibilities (purpose, inputs, outputs, dependencies, state), dependency rules, 20-step request data flow, fault boundaries, recommended tech stack.

**STATE_MACHINES.md (R):** For EVERY entity: all states with terminal/non-terminal flag, entry condition, allowed transitions, trigger, actions, work acceptance, recovery. Full transition tables.

**DATA_CONTRACTS.md (R):** Every domain object with typed fields, every API request/response shape, every value object, config schema, enum reference.

**CAPABILITIES.md (R):** Every capability with description, applicable entities, default value, runtime check. Matrix template. Negotiation rules.

**DECISIONS.md (E):** Each decision: ID, title, date, status, context, decision, rationale, consequences, alternatives considered.

**API_SPEC.md (R):** Every endpoint with full request/response shapes, SSE streaming format, error codes with HTTP mapping, auth, rate limiting, idempotency, request continuity contract.

**MODEL_REGISTRY.md (R):** Model ID format with BNF grammar, registry data structure, resolution algorithm pseudocode, validation rules, discovery, deprecation.

**OPENAI_COMPATIBILITY.md (R):** Request translation rules, response translation, feature mapping table, capability advertisement, known incompatibilities, gateway extensions.

**PROVIDER_ADAPTER_SPEC.md (R):** Full TypeScript interface, all type definitions, 6-phase lifecycle, error handling, extension vs playwright comparison.

**PROVIDER_CAPABILITY_MATRIX.md (R):** Full matrix of capabilities x providers/routes, per-provider detail tables, versioning, maintenance procedures.

**ACCOUNT_MANAGER.md (R):** 8-state lifecycle with transitions, configuration, health monitoring pseudocode, limit tracking, selection policy, failover, auth management.

**SESSION_MANAGER.md (R):** 10-state lifecycle with transitions, creation, reuse rules, concurrency, idle timeout, recovery, allocation pseudocode.

**TASK_LIFECYCLE.md (R):** 9-state lifecycle with transitions, creation, continuation contract, recovery, completion, cancellation.

**TASK_SCHEDULER.md (R):** 16-step deterministic order, admission control, account selection pseudocode, queueing and backpressure, dispatch, failure handling.

**REQUEST_LIFECYCLE.md (R):** 10-state lifecycle with transitions, processing pipeline, idempotency, task linkage, cancellation, 6 timeout classes.

**TOOL_CALLING.md (R):** Complete multi-round flow, session identity preservation, parallel tool calls, error handling, capability check.

**STREAMING.md (R):** SSE format, streaming flow, tool call streaming, idle timeout, client disconnect, error handling, usage tracking.

**RESOURCE_MANAGEMENT.md (R):** Resource categories, configurable limits, backpressure mechanism, resource monitoring pseudocode, queue management, worker tracking.

**DATABASE_SCHEMA.md (R):** All table definitions with columns, types, constraints, indexes, migration strategy, restart recovery pseudocode.

**ERRORS_AND_RECOVERY.md (R):** Error categories, retry semantics matrix (retryable, retry-after, new-session, account-switch), UNKNOWN_OUTCOME handling, cancellation types, recovery flows, circuit breaker.

**SECURITY.md (R):** Security principles, authentication, authorization, data protection, network security, provider security, content security, browser security, API security, secrets management, audit.

**PRIVACY.md (R):** Privacy principles, content logging controls, data collected and NOT collected, retention periods, deletion, access control, provider data, browser data, configuration.

**OBSERVABILITY.md (R):** Structured logging (4 levels, 14-field schema), metrics (30+ definitions), traces (OpenTelemetry), events (16 types), correlation model, dashboard integration, alerting rules.

**DASHBOARD_SPEC.md (R):** All pages with data fields, filters, charts, real-time updates, tech stack, component library.

**CONFIGURATION.md (R):** All options with types, defaults, validation, env var overrides, critical vs non-critical errors, minimal and production examples.

**STRUCTURE.md (R):** Complete source tree, dependency direction rules, provider-specific code boundary, shared types location, runtime data exclusion, testing structure, file naming conventions.

**TESTING.md (H):** Unit/integration/E2E/architecture-compliance strategy, mock approach, coverage requirements, test naming, fixtures, performance and security tests.

**IMPLEMENTATION_GUIDE.md (H):** 8-phase build order, per-phase deliverables and verification, integration rules, dependency injection, error handling strategy.

**ARCHITECTURE_CHECKLIST.md (H):** Verifiable items for API compliance, identity model, session management, account management, task continuity, security, database, observability, resource management. Sign-off table.

**ROADMAP.md (E):** 8-phase delivery plan with milestones, success criteria, future enhancements.

**README.md (T):** Project description, key features, quick start (prerequisites, install, configure, start, use), architecture overview, model ID format, config example, dashboard, docs links.

**DEVELOPMENT.md (T):** Prerequisites, getting started, project structure, dev commands, adding providers/routes, database migrations, testing guide, code style, debugging.

**AGENTS.md (H):** Before starting rules, identity rules, architecture rules, state machine rules, error handling, testing requirements, documentation rules, security rules, file locations, forbidden actions.

---

## PHASE 4: GENERATION ORDER

Files MUST be generated in dependency order. Do not generate a file before its dependencies exist.

### Batch 1: Foundation (no dependencies)
  1. 00_DOCS_INDEX.md
  2. GLOSSARY.md
  3. IDENTITY_MODEL.md

### Batch 2: Core Specs (depends on Batch 1)
  4. CONTEXT.md
  5. PROJECT_SPEC.md
  6. ARCHITECTURE.md
  7. STATE_MACHINES.md
  8. DATA_CONTRACTS.md
  9. CAPABILITIES.md
  10. DECISIONS.md

### Batch 3: API and Model (depends on Batch 1-2)
  11. API_SPEC.md
  12. MODEL_REGISTRY.md
  13. OPENAI_COMPATIBILITY.md

### Batch 4: Provider Layer (depends on Batch 1-2)
  14. PROVIDER_ADAPTER_SPEC.md
  15. PROVIDER_CAPABILITY_MATRIX.md

### Batch 5: Lifecycle (depends on Batch 1-2)
  16. ACCOUNT_MANAGER.md
  17. SESSION_MANAGER.md
  18. TASK_LIFECYCLE.md
  19. TASK_SCHEDULER.md
  20. REQUEST_LIFECYCLE.md

### Batch 6: Workflow and Infrastructure (depends on Batch 1-2)
  21. TOOL_CALLING.md
  22. STREAMING.md
  23. RESOURCE_MANAGEMENT.md
  24. DATABASE_SCHEMA.md
  25. ERRORS_AND_RECOVERY.md

### Batch 7: Operational (depends on Batch 1-2)
  26. SECURITY.md
  27. PRIVACY.md
  28. OBSERVABILITY.md

### Batch 8: UI and Config (depends on Batch 1-2)
  29. DASHBOARD_SPEC.md
  30. CONFIGURATION.md
  31. STRUCTURE.md

### Batch 9: Implementation (depends on Batch 1-8)
  32. TESTING.md
  33. IMPLEMENTATION_GUIDE.md
  34. ARCHITECTURE_CHECKLIST.md
  35. ROADMAP.md

### Batch 10: Intro and Ops (depends on Batch 1-9)
  36. README.md
  37. DEVELOPMENT.md
  38. AGENTS.md

Within each batch, files are independent and can be generated in parallel using multiple Task agents.

---

## PHASE 5: QUALITY STANDARDS

Every generated file MUST meet these standards.

### 5.1 Maximum Inline Detail

Every file MUST be self-contained. A coding model reading a single file MUST NOT need to guess at meanings.

Required inline elements:
- Definitions (every term used is defined or referenced)
- Data structures (every field with type, nullable, default)
- State machines (every state, every transition, every action)
- Algorithms (pseudocode for key logic)
- Examples (concrete examples with real values)
- Negative examples (what NOT to do)
- Error cases (every failure mode documented)

### 5.2 Pseudocode for Key Algorithms

Every file that describes logic MUST include pseudocode for:
- Decision-making algorithms
- State transitions
- Allocation/scheduling logic
- Validation logic
- Recovery logic

Pseudocode format:
  function functionName(input):
    if condition:
      return result
    for item in collection:
      if item matches criteria:
        process(item)
    return default

### 5.3 State Machine Completeness

Every state machine MUST define:
- All states (with terminal/non-terminal flag)
- Entry condition for each state
- Allowed transitions from each state
- Who/what causes each transition
- Actions performed on transition
- Whether new work is accepted
- Recovery behavior

### 5.4 Consistent Identity Vocabulary

Use these terms exactly (adapt names for project domain):
- Every entity has one canonical ID field
- Never use the same ID to mean two different things
- Never confuse entity types

### 5.5 Negative Examples

Every reference file MUST include "what NOT to do" sections:
  ### Forbidden
  - Do NOT do X
  - Do NOT assume Y
  - Do NOT confuse A with B

### 5.6 Cross-References

Files MUST cross-reference using exact filenames:
  See IDENTITY_MODEL.md for entity definitions.
  See STATE_MACHINES.md for lifecycle transitions.

Never duplicate canonical definitions. Always reference.

### 5.7 Diatusis Purity

Before writing any file, confirm its quadrant. During consistency scan, verify no file mixes quadrants.

Mixed content indicators (RED FLAGS):
- Reference file with "Step 1, Step 2" should be How-to or Tutorial
- Tutorial file with spec tables should be Reference
- How-to file with "because the design chose" should be Explanation
- Explanation file with numbered steps should be How-to

---

## PHASE 6: PRESETS

The user may specify a preset to limit which files are generated.

### Preset: full (default)
Generate all 38 files. No restrictions.

### Preset: api-only
Generate only API layer files:
  00_DOCS_INDEX.md, GLOSSARY.md, IDENTITY_MODEL.md,
  API_SPEC.md, MODEL_REGISTRY.md, OPENAI_COMPATIBILITY.md,
  DATA_CONTRACTS.md, ERRORS_AND_RECOVERY.md, README.md

### Preset: core-only
Generate foundation and core specs only:
  00_DOCS_INDEX.md, GLOSSARY.md, IDENTITY_MODEL.md,
  CONTEXT.md, PROJECT_SPEC.md, ARCHITECTURE.md,
  STATE_MACHINES.md, DATA_CONTRACTS.md, CAPABILITIES.md,
  DECISIONS.md, README.md

### Preset: lifecycle
Generate lifecycle-focused files:
  00_DOCS_INDEX.md, GLOSSARY.md, IDENTITY_MODEL.md,
  STATE_MACHINES.md, ACCOUNT_MANAGER.md, SESSION_MANAGER.md,
  TASK_LIFECYCLE.md, TASK_SCHEDULER.md, REQUEST_LIFECYCLE.md,
  README.md

### Preset: custom
User lists specific files to generate. Only generate those files plus 00_DOCS_INDEX.md and README.md (always required).

### Preset Detection
Check if the user message contains any of: "api-only", "core-only", "lifecycle", "custom", "full".
If not specified, default to "full".
If "custom", ask user which files they want.

---

## PHASE 7: CONSISTENCY SCAN

After generating all files, run these verification checks.

### 7.1 File Completeness Check
Verify all expected files exist using Glob.
Report: total found, total missing.

### 7.2 Terminology Consistency
Search all .md files for key terms.
Verify each term is used consistently across all files.
Report: any term used with different meanings.

### 7.3 Cross-Reference Check
For every "See X.md" reference, verify the target file exists.
Report: broken references.

### 7.4 Contradiction Detection
Search for patterns that commonly indicate contradictions:
- Same entity described with different fields in different files
- Same state machine with different transitions
- Same requirement stated differently
- Same error code with different meanings
Report: any contradictions found.

### 7.5 Diatusis Purity Check
For each file, verify it matches its declared quadrant:
- Reference files: no "Step 1" patterns, no "because" rationale
- How-to files: has numbered steps, assumes knowledge
- Tutorial files: sequential, assumes nothing
- Explanation files: has rationale, no numbered steps
Report: any files that mix quadrants.

### 7.6 Single Source of Truth
Verify that canonical definitions exist in only one file:
- Entity definitions: only in IDENTITY_MODEL.md (or equivalent)
- State machines: only in STATE_MACHINES.md (or equivalent)
- API contract: only in API_SPEC.md (or equivalent)
Report: any duplicate canonical definitions.

### 7.7 Naming Consistency
Verify all filenames follow the project naming convention.
Verify all cross-references use exact filenames.
Report: any naming mismatches.

### 7.8 Summary Report
After all checks, produce a summary:
  Total files generated: X
  Files missing: X (list them)
  Terminology issues: X (list them)
  Broken references: X (list them)
  Contradictions: X (list them)
  Quadrant violations: X (list them)
  Duplicate definitions: X (list them)
  Overall status: PASS or FAIL

---

## PHASE 8: REPORTING

After generation and consistency scan, produce a final report.

### Report Format

  ## Documentation Generation Complete

  ### Files Generated: X / 38
  List all files with: filename, Diatusis quadrant, line count

  ### Files Skipped: X
  List skipped files with reason

  ### Preset Used: [full|api-only|core-only|lifecycle|custom]

  ### Consistency Scan Results
  - Terminology: PASS/FAIL (issues listed if FAIL)
  - Cross-references: PASS/FAIL
  - Contradictions: PASS/FAIL
  - Diatusis purity: PASS/FAIL
  - Single source of truth: PASS/FAIL
  - Overall: PASS/FAIL

  ### Issues Found and Fixed
  List any issues that were detected and corrected during generation

  ### Recommendations
  - Skills to install for better results
  - Files that may need human review
  - Areas where the project analysis had low confidence

---

## EXECUTION SUMMARY

When this skill is triggered, follow these phases in order:

  Phase 0: Skill Discovery and Loading (load documentation-writer if available)
  Phase 1: Project Analysis (read everything, infer properties)
  Phase 2: Apply Diatusis Framework (tag every file, enforce purity)
  Phase 3: File Registry (38 core files, adapt names to project)
  Phase 4: Generation Order (dependency-aware batching)
  Phase 5: Quality Standards (maximum inline detail, pseudocode, state machines)
  Phase 6: Presets (full, api-only, core-only, lifecycle, custom)
  Phase 7: Consistency Scan (7 checks)
  Phase 8: Reporting (summary with status)

### Critical Rules

1. NEVER generate a file without first understanding the project
2. NEVER mix Diatusis quadrants in one file
3. NEVER skip the consistency scan
4. NEVER assume provider/project capabilities without evidence
5. ALWAYS use maximum inline detail
6. ALWAYS include pseudocode for key algorithms
7. ALWAYS cross-reference instead of duplicating
8. ALWAYS include negative examples ("what NOT to do")
9. ALWAYS verify identity invariants are consistent
10. ALWAYS produce the final report

### Agent Compatibility

This skill works with:
- Claude Code (load via .claude/skills/ or /plugin)
- OpenCode (load via .opencode/skills/)
- Cursor (load via .cursorrules or skills directory)
- Any agent that supports SKILL.md format

For agents without skill support:
- Copy the contents of this file into the agent system prompt
- Or read this file at the start of each session
