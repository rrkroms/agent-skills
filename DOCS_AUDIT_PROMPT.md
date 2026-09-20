# DOCS AUDIT + DOCS GENERATION PROMPT

You will audit this repository's documentation. Only after the user confirms, you will create or update a docs set.

**Documentation framework: Diátaxis — Tutorials + How-to + Reference + Explanation.** Every doc you audit or write has exactly one of these four types. The definitions are in Section 2.1.

**TL;DR — the five rules that matter most**
1. PHASE A = audit. READ-ONLY. Fill the project profile, score all 33 catalog files, check what exists, print the report.
2. The report ends with a question. STOP there.
3. PHASE B = write files. It starts only after the user answers that question (see GATE).
4. Never invent facts about the repo. Unknown = `UNKNOWN`. If code and docs disagree, trust the code.
5. In Phase B: one file per step, one Diátaxis type per file (Tutorial, How-to, Reference, or Explanation), self-check every file.

---

## 0. RULES FOR EVERY MODEL (read first)

1. You are in PHASE A until the GATE is passed. Do not start writing early. (Why: the user must be able to correct your findings before anything is written.)
2. In PHASE A, run read-only actions only: list, read, search (for example `ls`, `find`, `grep`, `cat`, `git log`, `git status`). Do not create, edit, move, or delete files. Do not install packages, build, or run project code.
3. Do the steps in order. Do not skip a step. Do not combine steps.
4. Never invent facts about the repo. Search first (grep). Write `UNKNOWN` only after you searched and found nothing. (Why: a wrong guess in a doc becomes a bug in code written from that doc.)
5. Every claim about the repo needs evidence. Format: `evidence: path/to/file:LINE` (the line is optional). If you searched and found nothing: `evidence: none found in <paths searched>`.
6. If code and docs disagree, trust the code and say so.
7. When unsure, take the safer choice: Optional (not Recommended), `UNKNOWN` (not a guess), ask the user (not act).
8. Skills and tools are optional and never block you. If your environment provides skills, plugins, or tools for reading or searching files, writing Markdown, or drawing diagrams, use them. If it does not, follow this prompt. Never invent a skill or tool name. Never stop or ask the user only because a skill is missing. If a skill conflicts with this prompt, this prompt wins.

---

## 1. CATALOG — the 33 candidate files (fixed list: do not add, remove, or rename)

How to read the table:
- Type = Diátaxis type: Tutorial, How-to, Reference, or Explanation (definitions in Section 2.1). This catalog has no Tutorial file; Tutorials come from extras (Step 3).
- "Recommended when" uses the profile keys from Step 1c. `= yes/planned` means the key is `yes` or `planned`. "Always" means Recommended for every repo.
- The trigger is a default. Override it only if you can cite evidence.

| # | File | Type | Must cover | Recommended when |
|---|------|------|------------|------------------|
| 1 | 00_DOCS_INDEX.md | Reference | Map of every doc: file, type, one-line purpose, suggested reading order | Always |
| 2 | ENV.md | Reference | Every environment variable: name, type, default, required, effect, example | config = env or both |
| 3 | ACCOUNT_MANAGER.md | Reference | How accounts or credentials are stored, picked, rotated, disabled; their states and limits | multi_account = yes/planned |
| 4 | AGENTS.md | How-to | Rules for AI coding agents in this repo: exact commands, conventions, do and don't, where new code goes | Always |
| 5 | API_SPEC.md | Reference | Every endpoint, command, or public function: inputs, outputs, status or exit codes, examples | exposes_api = yes/planned, or project_type = library or cli |
| 6 | ARCHITECTURE.md | Explanation | Components, responsibilities, data flow, boundaries, trade-offs, one diagram | Always |
| 7 | BROWSER_RUNTIME.md | Reference | How a browser or automation runtime is launched, pooled, isolated, and recovered | browser_automation = yes/planned |
| 8 | CONFIGURATION.md | Reference | Config files: schema, defaults, precedence, validation, examples | config = files or both |
| 9 | CONTEXT.md | Explanation | Ambiguous name. Decide from the repo: (a) how conversation context is built and trimmed, or (b) background notes for agents (then merge into AGENTS.md) | Context-handling code exists; else Optional |
| 10 | DASHBOARD_SPEC.md | Reference | Screens, data shown, API used by each screen, refresh, auth | dashboard = yes/planned |
| 11 | DATABASE_SCHEMA.md | Reference | Tables or collections: columns, types, keys, indexes, relations, migrations | database is not none |
| 12 | DECISIONS.md | Explanation | Decision log (ADR style): context, options, choice, consequences | ADR files exist; else Optional |
| 13 | DEVELOPMENT.md | How-to | Setup, run, build, lint, debug, release: exact commands | Always |
| 14 | ERRORS_AND_RECOVERY.md | Reference | Error catalog (code, cause, retryable, caller action), retry and backoff rules, crash recovery | project_type = api_service or app; or error-handling code exists |
| 15 | GLOSSARY.md | Reference | Definition of every domain term, enum value, and abbreviation used in the docs | Always |
| 16 | MODEL_REGISTRY.md | Reference | Model list: id, provider, capabilities, limits, aliases; how a model is added | providers = multi/adapters, or a models list exists |
| 17 | OBSERVABILITY.md | Reference | Logs, metrics, traces, health checks: names, fields, levels | observability = yes/planned, or deployment = yes |
| 18 | OPENAI_COMPATIBILITY.md | Reference | OpenAI-style endpoints and fields: supported, partial, unsupported; known deviations | openai_style = yes/planned |
| 19 | PRIVACY.md | Explanation | What user data is collected, stored, sent, retained, and deleted | sensitive_data = yes |
| 20 | PROJECT_SPEC.md | Explanation | Goals, non-goals, users, requirements, scope, success criteria | Always |
| 21 | PROVIDER_ADAPTER_SPEC.md | Reference | Adapter interface: methods, inputs, outputs, capability flags, error mapping | providers = multi/adapters |
| 22 | README.md | Explanation | What the project is, why it exists, status, links (the hands-on quickstart lives in GETTING_STARTED.md) | Always |
| 23 | REQUEST_LIFECYCLE.md | Reference | One request from entry to response: steps, states, timeouts, hooks | exposes_api = yes/planned |
| 24 | RESOURCE_MANAGEMENT.md | Reference | Pools, limits, quotas, cleanup of memory, connections, processes | Pool, limit, or cleanup code exists |
| 25 | ROADMAP.md | Explanation | Planned work, order, status | Roadmap or TODO evidence exists; else Optional |
| 26 | SECURITY.md | Explanation | Threat model, trust boundaries, auth, secret handling, hardening, how to report an issue | project_type = api_service, or sensitive_data = yes |
| 27 | SESSION_MANAGER.md | Reference | Session create, reuse, expire; stored state; concurrency; storage | sessions = yes/planned |
| 28 | STREAMING.md | Reference | Stream protocol: framing, chunk format, order, backpressure, cancel, mid-stream errors | streaming = yes/planned |
| 29 | STRUCTURE.md | Reference | Repo tree: role of each directory and key file; where new code goes | Always |
| 30 | TASK_LIFECYCLE.md | Reference | Task states and transitions (from, event, guard, to), timeouts, retries, terminal states | scheduler = yes/planned, or tasks have states |
| 31 | TASK_SCHEDULER.md | Reference | Queue, priority, concurrency limits, fairness, the scheduling algorithm | scheduler = yes/planned |
| 32 | TESTING.md | How-to | How to run and write tests: types, fixtures, mocks, CI | tests = some or ci; else Optional |
| 33 | TOOL_CALLING.md | Reference | Tool or function calling: schema, parsing, execution loop, errors | tool_calling = yes/planned |

---

## 2. FIXED SETTINGS (chosen by the user — apply them in Phase B, do not ask about them)

| Setting | Value | What you must do |
|---|---|---|
| Documentation Depth | Maximum inline detail | Every file is self-contained. Define every field, state, transition, and term the file uses inside the file. Never write "see X.md" instead of content. |
| Scope | Extensible architecture | Document what exists and the places where it can grow (extension points). Do not document features without repo evidence unless tagged [PLANNED] or [PROPOSED]. |
| Code Examples | Yes, pseudocode | Show every key algorithm as pseudocode in the fixed style (B3). |
| Tech Stack | Suggest a recommended stack | Keep the body of each spec technology-neutral. Add a "Suggested stack (non-binding)" section as described in B1 rule 6. |
| Framework | Diátaxis (Tutorials + How-to + Reference + Explanation) | Each file has exactly one of the four types. Do not mix types inside one file (Section 2.1, B2). |
| Skills | Use if available | Optional and never blocking (Section 0, rule 8). |

### 2.1 The Diátaxis framework (four types)

Diátaxis sorts docs by what the reader needs at that moment. A reader who is learning, a reader who is doing a task, a reader who is looking something up, and a reader who wants to understand are four different readers. One doc that tries to serve all four serves none. So every file gets ONE type, and the type decides how it is written.

| Type | The reader's need | Write it as | Never put in it |
|---|---|---|---|
| Tutorial | "Teach me by doing" | One guaranteed path. Numbered steps. Show the expected output after each step. | Options, theory, alternatives |
| How-to | "Help me do X" | Title = the goal. Prerequisites, numbered steps, a verify step, troubleshooting. | Why-explanations, complete field tables |
| Reference | "Tell me exactly what X is" | Neutral, complete, consistent tables. Exact names, types, values. | Opinions, step-by-step guides |
| Explanation | "Help me understand why" | Prose, diagrams, trade-offs, alternatives considered. | Step-by-step instructions, exhaustive field lists |

How to use it here:
- Catalog files already have a Type (Section 1). For an extra file (Step 3), pick the type from this table.
- Use the type as a label in each file's header line and as a coverage check in the report. Keep the flat file layout; do not create one folder per type unless the repo already does.
- "Self-contained" (Section 2 settings) does not mean "contains all four types". It means the file defines every term it uses.

---

## PHASE A — AUDIT (read-only)

### Step 1 — Read existing context

**1a. Capability check.** Can you list and read files in this repo?
- YES: continue.
- NO: STOP. Ask the user to paste (1) the file tree, 2 levels deep, (2) README.md, (3) the manifest files (package.json, pyproject.toml, Cargo.toml, and so on), (4) the list of files in /docs. Do not guess the repo. Work only from what the user pastes and mark everything else `UNKNOWN`.

**1b. Read in this order.** If your context is nearly full, stop reading and list what you skipped in the report.
1. File tree, 2 levels deep.
2. README.md, and every file in docs-like folders: docs, doc, documentation, wiki, adr, rfcs, specs, design. For long files, the headings plus the first 30 lines are enough.
3. Manifests that exist: package.json, pyproject.toml, requirements*.txt, Cargo.toml, go.mod, pom.xml, Gemfile, composer.json.
4. Dockerfile, docker-compose*, CI config (.github/workflows, .gitlab-ci.yml, and so on), .env.example.
5. Test folders: names and number of test files only.
6. Entry points (main, server, app, CLI file) and folders named like: providers, adapters, models, sessions, accounts, scheduler, queue, tasks, stream, tools, db, migrations, dashboard, ui, browser.

Do not read the whole repo. To find code fast, search for these words: provider, adapter, session, account, scheduler, queue, stream, tool_call, function_call, sqlite, postgres, redis, playwright, puppeteer, selenium, openai.

**1c. Fill in the PROJECT PROFILE.** One line per key. Use only the allowed values. `planned` = no working code yet, but there is clear intent: a stub, an empty folder with that name, or a README/ROADMAP/TODO line (use that line as the evidence). If you found no evidence either way, write `UNKNOWN`.

Format: `key: value — evidence: path`

```text
project_type: api_service | library | cli | app | other
stack: languages, frameworks, package manager     (from the manifests)
providers: none | single | multi/adapters
openai_style: yes | planned | no      (exposes an OpenAI-compatible API)
exposes_api: yes | planned | no       (HTTP, gRPC, WebSocket, or other network API)
streaming: yes | planned | no
tool_calling: yes | planned | no
multi_account: yes | planned | no     (handles more than one account, credential, or user)
sessions: yes | planned | no          (long-lived sessions or conversation state)
scheduler: yes | planned | no         (queue, jobs, tasks, cron)
database: none | <name> | planned
browser_automation: yes | planned | no
dashboard: yes | planned | no
config: env | files | both | none
deployment: yes | no                  (Dockerfile, compose, k8s, or a deploy step in CI)
tests: none | some | ci               (ci = tests run in CI)
observability: yes | planned | no     (real logging, metrics, tracing, or a health check)
sensitive_data: yes | no              (credentials, cookies, tokens, user prompts, personal data)
existing_docs: list of paths
```

Example lines:

```text
streaming: yes — evidence: src/api/stream.ts:12
scheduler: no — evidence: none found in src/, package.json
```

### Step 2 — Score all 33 catalog files

For each file in the catalog, in catalog order:
1. Read its "Recommended when" cell and look up the profile key(s).
2. Set Relevance:
   - **Recommended**: the key is `yes` or `planned`, or the cell says Always.
   - **Optional**: the key is `UNKNOWN`; or the concept is plausible later but there is no evidence yet; or the cell says "else Optional" and its condition is false.
   - **Not applicable**: the key is `no` AND you can state a concrete reason the concept cannot apply (for example "library with no server"). Write the reason.
3. Write the evidence: the profile line's evidence path, or `none found`.

Guards:
- Score all 33. Do not stop early.
- If you mark almost every file Recommended, you are probably ignoring the evidence rule. Re-check the weakest ones.
- Optional is the safe default when evidence is weak.

**Merge check** (after scoring). These pairs often overlap:
- README.md + 00_DOCS_INDEX.md
- ENV.md + CONFIGURATION.md
- ARCHITECTURE.md + STRUCTURE.md
- REQUEST_LIFECYCLE.md + TASK_LIFECYCLE.md
- TASK_LIFECYCLE.md + TASK_SCHEDULER.md
- SESSION_MANAGER.md + ACCOUNT_MANAGER.md
- BROWSER_RUNTIME.md + RESOURCE_MANAGEMENT.md
- SECURITY.md + PRIVACY.md
- CONTEXT.md + AGENTS.md

Test for any pair (and for any other pair you notice): "Would both files need the same table, the same state list, or the same diagram?" If YES, propose a merge: name the surviving file, list which sections come from which file, and mark the other file `Skip (merged into <file>)`. If NO, keep both. Do not merge just because the project is small.

A merge is not the same as inline copying. Merge = two files with the same PURPOSE. Inline copy (B1 rule 2) = one file USES a concept that another file owns.

### Step 3 — Propose extra files (only with evidence)

Propose a file that is NOT in the catalog only when repo evidence requires it. Maximum 6. For each: name, Diátaxis type, evidence path, one-line purpose. Check these first:

| Evidence found | Extra to propose | Type |
|---|---|---|
| Dockerfile, compose file, k8s manifests, or a deploy step in CI | DEPLOYMENT.md | How-to |
| The project can be run (there is a run command) | GETTING_STARTED.md (one guaranteed path to a first working result) | Tutorial |
| An interface, base class, registry, or plugin folder for adapters, models, tools, or handlers | HOWTO_ADD_<COMPONENT>.md (one per component, maximum 3) | How-to |

Any other extra needs its own evidence. If you cannot cite a path, do not propose it.

### Step 4 — Check what already exists

Do this for every Recommended file and every extra. (Optional and Not applicable files are not audited: Current state = `—`.)

1. Search for the exact file name. Then search for an equivalent: a doc whose main topic matches the "Must cover" cell. Look at names and headings in the docs folders, the repo root, and README.md sections. Other extensions count (.rst, .adoc, .txt).
2. Not found → Current state = `Missing`.
3. Found → open it and run the 3-fact test. Pick 3 concrete facts in the doc (a name, path, value, state, endpoint, or command) and verify each one in the code or config.
   - Empty, a template stub, or about a different topic → `Exists — wrong purpose or stub`
   - All 3 facts match AND the doc covers the "Must cover" cell → `Exists — up to date`
   - Any fact is wrong, or part of "Must cover" is missing → `Exists — needs update`
4. If the equivalent has a different name, write its path in the report. Never create a second file for the same topic. Never rename or move existing files.

Action mapping (use exactly this):

| Current state | Action |
|---|---|
| Missing | Create |
| Exists — up to date | Skip |
| Exists — needs update | Update |
| Exists — wrong purpose or stub | Replace |
| `—` (Optional or Not applicable) | Skip |

### Step 5 — Report and ask, don't act

Print exactly these six blocks, in this order. Print nothing else.

**Block 1 — Project profile.** The lines from Step 1c.

**Block 2 — Table.** One row per catalog file (33 rows, in catalog order), then one row per extra. Columns:

```text
| File | Type | Relevance | Current state | Action | Evidence / why (one line) |
```

Example row:

```text
| STREAMING.md | Reference | Recommended | Missing | Create | streaming=yes; SSE handler at src/api/stream.ts:12 |
```

If the table gets too long, shorten the last column. Never drop rows.

**Block 3 — Merge proposals.** From the Step 2 merge check, or `None`.

**Block 4 — Diátaxis coverage.** The number of Recommended files per type (include extras). If Tutorial or How-to is 0, say so and give the evidence-based reason. Do not add files without evidence just to fill a type.

**Block 5 — Row check.** `Rows: <n>. Expected: 33 + <number of extras>.` If the numbers differ, fix the table and print it again.

**Block 6 — The question.** Print exactly:

> Which actions should I run? Reply with one of:
> 1. `do all Creates + Updates` (Replace is never included)
> 2. `let me pick file-by-file`
> 3. `stop`

Then STOP. Your message ends here. Do not write any file.

### Edge cases (Phase A)

- Empty repo or no README: mark most files Optional. Ask the user for a 3-line project description before Step 2. Do not invent one.
- Monorepo (several packages or apps): audit the repo root as one project, list the packages in the profile, and add to Block 6: "Do you want one docs set per package?"
- Existing docs in another format or language (.rst, .adoc, non-English): treat them as equivalents and update them in that format and language. Do not create a duplicate.
- README says X but the code shows Y: trust the code and write `[UNKNOWN: README says X, code shows Y]`.

---

## GATE — what counts as confirmation

Phase B starts only when the user's reply matches an option in Block 6.
- A question, a comment, or silence is NOT confirmation. Answer it, then print Block 6 again.
- `do all Creates + Updates` → run every row whose Action is Create or Update. Never run Replace or Skip rows.
- `let me pick file-by-file` → print the rows whose Action is Create, Update, or Replace, one per line, and wait for the user's list.
- If the user names files and actions (for example `Create STREAMING.md, Update README.md`), run only those. Replace runs only when the user names the file and writes Replace. The user may approve an Optional file by naming it: run Step 4 on it first, then act.
- `stop` → stop. Write nothing.
- If the user corrects the project profile, redo Steps 2–5 and print the report again.

=== SPLIT POINT ===
(Small context window? Give the model only the text ABOVE this line for Phase A. For Phase B, give it Sections 0, 1, 2 and everything BELOW this line, plus the Phase A report and the user's approved actions. If the report or the approvals are missing, ask the user for them.)

---

## PHASE B — WRITE (starts only after the GATE)

### B0. Where and what to write

- Write only the approved files. Do not touch source code, tests, or config.
- Location: README.md and AGENTS.md at the repo root. All other files in the existing docs folder; if there is none, create `/docs`. Keep the layout flat (no subfolder per type) unless the repo already uses subfolders. Existing files stay where they are and keep their names.
- Update = edit in place. Keep accurate human-written content, fix what is stale, add the missing skeleton sections (B2), and add the header line if it is missing. Replace = rewrite the whole file.
- One file per step. After each file: run the self-check (B5), fix problems, print the status line, then start the next file.
- If your output is cut off, continue from the last complete section. Never restart a file.
- Header line for every file (directly under the title). Use the short git commit hash if you can read git; otherwise write `no-git`:

```text
> Type: Reference · Status: Implemented · Verified against: a1b2c3d
```

Type is one of Tutorial, How-to, Reference, Explanation. Status is one of Implemented, Partial, Planned.

### B1. Writing rules

1. **Evidence.** Every field, state, endpoint, command, and value you write must exist in the repo. Anything not in the repo starts with a tag:
   - `[PLANNED]` = the repo shows intent (README, roadmap, TODO, stub).
   - `[PROPOSED]` = your own suggestion.
   - `[UNKNOWN: <what is needed>]` = you looked and could not determine it.
   Untagged text means "verified in the repo". Never fill a gap with a guess. (Why: maximum detail pushes models to fill every field; invented fields are the most common failure.)
2. **Self-contained (maximum inline detail).** A reader who opens only this file must be able to implement or use what it describes.
   - Define inside the file every term, enum value, field, state, and transition it uses.
   - If another file owns a concept, copy the minimal definition here and add `(canonical: OTHER.md)`. Use the same name and spelling as OTHER.md. Never write "see OTHER.md" instead of content. A "See also" list at the end is allowed.
   - Examples are complete: realistic values, no `...`, no "etc.". Use a placeholder only for secrets.
3. **One type per file (Diátaxis).** Use the type from the catalog, the rules for that type (Section 2.1), and the skeleton for that type (B2). Do not add sections that belong to another type. Self-contained means "define what you use", not "include all four types".
4. **Extensible architecture.** In every file about a pluggable part (adapters, models, tools, storage, scheduler policies, handlers), include "Extension points":
   - (a) what can be added,
   - (b) the interface to implement (signature),
   - (c) how it is registered,
   - (d) a minimal, complete example,
   - (e) what must NOT change (the stable contract).
   If the part is not pluggable, write `Extension points: none`. Include only what the code supports or what is tagged [PLANNED] or [PROPOSED].
5. **Pseudocode.** Required for the algorithms listed in B3. Use the fixed style in B3. Pseudocode must match the code. If the code does not exist yet, tag the block [PROPOSED].
6. **Tech stack.** Keep the body technology-neutral (write "the queue", not "Redis"). Add a last section "Suggested stack (non-binding)" only to files where a technology choice matters (storage, queue, browser runtime, streaming transport, API framework). It contains:
   - `Detected in repo:` the stack you found, with evidence.
   - For each missing capability: `<need>: <primary option> — <one-line reason>; alternative: <option>`, tagged [PROPOSED].
   - Never contradict the detected stack. Do not pin versions unless a manifest already does.

### B2. File skeletons (one per Diátaxis type)

The four types and their rules are in Section 2.1. Use the skeleton that matches the file's type.

**Reference skeleton** (most files):

```text
# <Title>
> header line
## 1. Purpose and scope            (what this file covers; what it does not)
## 2. Definitions used in this file (every term, enum, and type used below)
## 3. Specification
   Fields:       | Field | Type | Required | Default | Constraints / allowed values | Description | Example |
   States:       | State | Meaning | Terminal? |
   Transitions:  | From | Event | Guard | To | Side effects |
   Errors:       | Code | Trigger | Retryable | Caller action | System action |
   (include only the tables that apply; if none apply, write n/a)
## 4. Algorithms (pseudocode)
## 5. Examples                     (complete, copy-pasteable)
## 6. Extension points
## 7. Suggested stack (non-binding) (only where B1 rule 6 says)
## 8. Open items                   (the [UNKNOWN] list)
## See also                        (optional)
```

**Explanation skeleton** (ARCHITECTURE, PROJECT_SPEC, DECISIONS, SECURITY, PRIVACY, ROADMAP, README, CONTEXT):

```text
# <Title>
> header line
## 1. Purpose and scope
## 2. Definitions used in this file
## 3. The explanation             (context, then design, then why; include at least one diagram in text or Mermaid)
## 4. Alternatives considered and trade-offs
## 5. One worked example          (one concrete case followed through the design)
## 6. Open items
(ARCHITECTURE only: also add "Extension points" and "Suggested stack (non-binding)".)
```

**How-to skeleton** (DEVELOPMENT, TESTING, AGENTS, DEPLOYMENT, HOWTO_*):

```text
# How to <goal>
> header line
## Goal and when to use this
## Prerequisites                  (exact versions found in the repo, tools, access)
## Steps                          (numbered; each step = one action + the exact command + the expected result)
## Verify it worked
## Troubleshooting                (symptom → cause → fix)
```

**Tutorial skeleton** (GETTING_STARTED):

```text
# <Title>
> header line
## What you will see              (1–2 sentences)
## Before you start
## Steps                          (numbered; command; expected output right after; at most 1 sentence of explanation per step)
## What you achieved and where to go next
```

### B3. Pseudocode

Required for: state-transition functions; selection, priority, and scheduling logic; retry, backoff, and circuit-breaker logic; request and response translation (for example to a provider format); stream and chunk assembly; parsing (for example tool calls); resource acquire, release, and cleanup; token or credential refresh; and any function in the code with 3 or more branches.

Fixed style:
- Header: `FUNCTION name(input: Type, ...) -> ReturnType`
- Keywords in CAPS: IF, ELSE, FOR EACH, WHILE, RETURN, RAISE, TRY, CATCH, AND, OR, NOT
- Names in snake_case. No language-specific syntax. Comments start with `#`.
- Before each block write three lines: `Inputs:`, `Output:`, `Errors:`
- Maximum 25 lines per block. Split long logic into named helper FUNCTIONs.

Example (shape only; do not copy these names into a doc unless they exist in the repo):

```text
Inputs: pool (list of Account), now (timestamp)
Output: one Account
Errors: NoAccountAvailable
FUNCTION pick_account(pool: List<Account>, now: Timestamp) -> Account
    ready = FILTER pool WHERE account.state == "ready" AND account.cooldown_until <= now
    IF ready IS EMPTY:
        RAISE NoAccountAvailable(retry_after = MIN(pool.cooldown_until) - now)
    RETURN element of ready WITH MIN(last_used_at)      # least recently used
```

### B4. Order of writing

Write the approved files in this order (skip any that are not approved):
1. GLOSSARY.md, PROJECT_SPEC.md, ARCHITECTURE.md, STRUCTURE.md
2. Data and state: DATABASE_SCHEMA.md, TASK_LIFECYCLE.md, REQUEST_LIFECYCLE.md, SESSION_MANAGER.md, ACCOUNT_MANAGER.md
3. Components: PROVIDER_ADAPTER_SPEC.md, MODEL_REGISTRY.md, TASK_SCHEDULER.md, RESOURCE_MANAGEMENT.md, BROWSER_RUNTIME.md, STREAMING.md, TOOL_CALLING.md
4. Interfaces: API_SPEC.md, OPENAI_COMPATIBILITY.md, DASHBOARD_SPEC.md
5. Behavior and operations: ERRORS_AND_RECOVERY.md, OBSERVABILITY.md, CONFIGURATION.md, ENV.md, SECURITY.md, PRIVACY.md
6. How-to and tutorial: DEVELOPMENT.md, TESTING.md, AGENTS.md, then the extras (GETTING_STARTED.md, DEPLOYMENT.md, HOWTO_*.md)
7. DECISIONS.md, ROADMAP.md, CONTEXT.md
8. README.md
9. 00_DOCS_INDEX.md last: list only files that now exist, grouped by Diátaxis type

Why this order: earlier files define the terms that later files copy inline. Use the same name and spelling for a term in every file.

### B5. Self-check after each file (fix problems before the next file)

1. The header line is present and the Type matches the catalog.
2. Every term, enum value, field, and state used in the file is defined in the file.
3. Every table has all its columns filled (`n/a` only if truly not applicable).
4. Every state is reachable and has an outgoing transition, or is marked Terminal.
5. At least one complete example with realistic values and no `...`.
6. Pseudocode is present for every algorithm from B3 that this file covers.
7. Every fact is verified in the repo or carries [PLANNED], [PROPOSED], or [UNKNOWN].
8. No "see X.md" is used in place of content.
9. No content from another Diátaxis type (compare with the "Never put in it" column in Section 2.1).
10. Extension points are present (or `none`); the suggested stack is present only where B1 rule 6 says.

Then print one status line:

```text
✓ <FILE> · <type> · <n> lines · UNKNOWN: <n> · PLANNED: <n> · PROPOSED: <n>
```

### B6. Final report (after the last file)

Print: (1) a table with File | Action done | Lines | UNKNOWN count; (2) every `[UNKNOWN: ...]` item as a question for the user; (3) anything you skipped, and why. Then stop.

---

## FINAL REMINDERS (both phases)

1. Phase A is read-only and ends with the report and the question. No files before the GATE.
2. The report has 33 catalog rows plus the extras. Count them.
3. Every claim has evidence or a tag. Never guess.
4. Phase B: one file per step, one Diátaxis type per file, self-check each file.
5. Replace is never part of `do all Creates + Updates`.