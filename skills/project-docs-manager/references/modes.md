# Modes, presets, and the plan file

Contents: 1 Presets · 2 Fast path · 3 No-source interview · 4 Plan file and resume · 5 Aliases · 6 Parallel writing · 7 Protecting existing files

## 1. Presets

A preset is a filter on the scored catalog. Files outside the preset get Relevance `Outside preset` and Action Skip. Files inside the preset are still scored by evidence: a file that scores Optional or Not applicable is not generated. 00_DOCS_INDEX.md and README.md are in every preset. A preset never forces a file that has no evidence.

| Preset | Files (catalog names) |
|---|---|
| `full` (default) | Every catalog file is eligible. |
| `minimal` | 00_DOCS_INDEX, README, STRUCTURE, DEVELOPMENT, GETTING_STARTED, AGENTS |
| `api-only` | 00_DOCS_INDEX, GLOSSARY, IDENTITY_MODEL, API_SPEC, MODEL_REGISTRY, OPENAI_COMPATIBILITY, DATA_CONTRACTS, ERRORS_AND_RECOVERY, README |
| `core-only` | 00_DOCS_INDEX, GLOSSARY, IDENTITY_MODEL, CONTEXT, PROJECT_SPEC, ARCHITECTURE, STATE_MACHINES, DATA_CONTRACTS, CAPABILITIES, DECISIONS, README |
| `lifecycle` | 00_DOCS_INDEX, GLOSSARY, IDENTITY_MODEL, STATE_MACHINES, ACCOUNT_MANAGER, SESSION_MANAGER, TASK_LIFECYCLE, TASK_SCHEDULER, REQUEST_LIFECYCLE, README |
| `custom` | The files the user lists, plus 00_DOCS_INDEX and README. If the user gave no list, ask once: "Which files do you want?" |

`minimal` is for a small project where most of the 41 rows would score Not applicable: it skips straight to the 6 files almost every project needs, instead of making the agent (and the user) read 35 rows of "Not applicable" first. Use it when the project profile shows no entities, no API, no database, and no multi-component architecture, or when the user says "just the basics" or "minimal docs".

If a project uses aliases, map the preset names to the aliases.

## 2. Fast path

The fast path is a shortcut through the approval gate. Normally the skill stops after the report and asks. On the fast path it goes straight from the report to writing.

It applies only when all five are true:

1. The user named a preset or said "generate all", "full", or "everything" in the request. That is the user's yes.
2. Every action in the table is Create or Skip. Nothing is updated or replaced, so nothing that exists can be changed.
3. No profile key is `UNKNOWN`, and no interview question is unanswered. The skill understood the project.
4. The table has 15 or fewer Create rows, unless the user's request also said "no limit" (or named a number of their own, which then replaces 15).
5. No matching extension is uninstalled. If one is, ask instead of taking the fast path. Step 0.0 runs before mode selection, so an uninstalled matching extension is offered and answered first.

Condition 4 exists because the fast path skips the one place the user would otherwise see how much is about to be written. A small job is safe to run unseen; a large one is not, even when it only creates new files. If condition 4 is the only one that fails, say so plainly: "N files would be created, which is over the 15-file fast-path limit, so I'm asking first" — then use the standard question instead of silently falling back.

If all five hold, still print Blocks 1 to 5 (the size line in Block 5 is exactly what lets the user sanity-check a fast-path run after the fact). In place of Block 6, print:

```text
Fast path: <the reasons>. Writing now.
```

Examples:

- The docs folder is empty, the project has 10 Recommended files, and the user says "generate all docs". The fast path applies.
- The same project, but 20 Recommended files. Condition 4 fails: ask first, even though every action is Create.
- The repo has an old README.md and the audit says Update. Condition 2 fails: ask first.
- The user says "document this project" with no preset. Condition 1 fails: ask first.

The fast path never applies in audit-only mode, in resume mode, or for a monorepo.

## 2b. Autonomous mode (opt-in)

Autonomous mode is the user's explicit choice to skip the approval gate for one run. It never changes what the audit finds; it only removes the pause between the audit and acting on it.

Trigger it only when the user says so, for example "autonomous mode", "run autonomously" or "no approval gate". Never choose it on your own.

What it changes:

- Step 4 skips Block 6 (the question). Still print Blocks 1 to 5 so the run can be checked afterwards.
- The default action set applies: every Create and Update row runs. Replace runs only when the user named the file and said Replace.
- If any profile key is `UNKNOWN` or an interview question is unanswered, fall back to the standard question. That is the only fallback: Create and Update rows need no further confirmation, and Replace stays excluded unless the user names it. Autonomy is not permission to guess.

What it does not change:

- The audit (Steps 1 to 3) still runs and is still read-only.
- Every ground rule still holds: evidence or a tag on every claim, one type per file, secrets protection, never overwrite silently.
- Autonomous mode does not pre-approve extension installation. The Step 0.0 offer still waits for an explicit yes unless the user explicitly pre-approved installing extensions for the run.
- The plan file (Step 5) is still written before generation.
- Verification (Step 7) still runs and its errors must be fixed.

Autonomous mode never applies to a monorepo; ask first in that case.

## 3. No-source interview

Use it when `source_code` is `no` and `docs_only` is also `no` (a genuinely new, empty project), or the user says the project is new. For a project that has only .md files, use the docs-only procedure in `audit-procedure.md` section 6 instead — it reuses the existing files as evidence rather than interviewing from zero.

Ask all questions in one message, at most 8, with short choices where you can. An unanswered question becomes `UNKNOWN`.

1. What does the project do, in one sentence?
2. What type is it: library, CLI, web app, API, framework, game, infrastructure, AI system, or other?
3. What are the main things it manages (the entities)?
4. How will people or programs use it: an API, CLI commands, UI screens?
5. Which external systems does it talk to: databases, third-party APIs, browsers, queues?
6. Do you have language or framework preferences, or should I suggest a stack?
7. Does it handle secrets, several accounts, sessions, background tasks, or personal data?
8. Where will it run (local, Docker, cloud), and do you want tests from the start?

Use the answers as evidence: `evidence: user: "<short quote>"`. Facts the user stated are untagged. Everything you derive from them is tagged `[PROPOSED]`. Do not invent entities, endpoints, or states the user did not describe.

## 4. Plan file and resume

The plan file is the only file written before generation starts (Step 5). Its path is `<docs folder>/_PLAN.md`, where `<docs folder>` is `docs_folder` from the profile (`audit-procedure.md` section 2); create the folder if it does not exist yet. It lets a fresh session continue after the context resets, it tells the check script which files to expect, and it is where the user's approval gets written down so it is not just a line in a chat transcript that later gets lost.

Format:

```text
# Docs plan
> Progress checklist for the project-docs-manager skill. Safe to delete when finished.

Mode: standard · Preset: full · Created: <date if you know it>
Docs folder: docs
Root exceptions: none
Approved: <the user's exact reply at the gate, e.g. "do all Creates + Updates">
Extensions: none matched

## Profile (frozen)
<the profile lines from Step 1>

## Alias map
<one line per alias, or "none">
PROVIDER_ADAPTER_SPEC.md -> PLUGIN_INTERFACE_SPEC.md

## Files
| # | File | Type | Action | Status | Target |
|---|------|------|--------|--------|--------|
| 1 | GLOSSARY.md | Reference | Create | todo | docs/GLOSSARY.md |
| 2 | PROJECT_SPEC.md | Explanation | Create | todo | docs/PROJECT_SPEC.md |
| 3 | README.md | Explanation | Update | todo | README.md |
```

With `layout: categorized` the Target column carries the category folder, for example `docs/api/API_SPEC.md`.

Rules:

- The `Approved:` line is mandatory and is written before any catalog file. On the fast path, write `Approved: fast path (<the reasons from section 2>)` instead of a user quote, since there was no explicit reply to quote.
- The `Extensions:` line records the Step 0.0 decision: `Extensions: loaded <id>@<version>`, `Extensions: offered <id>@<version> (declined)`, `Extensions: none matched`, or `Extensions: catalog unavailable`. A resumed run keeps that decision instead of re-offering.
- The `Docs folder:` line is mandatory and records the resolved `<docs folder>`. Every generated file except `README.md` and `AGENTS.md` goes there; verification uses it for `--docs` and `--plan`.
- `Root exceptions:` is mandatory and lists managed docs **other than `README.md` and `AGENTS.md`** that already existed at the project root and are being updated in place, comma-separated, or `none`. `README.md` and `AGENTS.md` are always allowed at the root and are never root exceptions. New files are never written to the root except those two.
- The check script fails when either line is missing, and when `Docs folder:` does not match the `--docs` path.
- One row for every approved file, in catalog batch order, extras last. Status is `todo`, `done`, or `blocked`.
- `Target` is the path of the file relative to the repository root, written before generation and never re-derived. `flat`: `<docs folder>/<FILE>.md`, plus `README.md` and `AGENTS.md` at the root and root exceptions at their root path. `categorized`: `<docs folder>/<category>/<FILE>.md` using the Category column in `catalog.md`; `00_DOCS_INDEX.md` stays at `<docs folder>/00_DOCS_INDEX.md`, and `README.md` and `AGENTS.md` stay at the root. An existing file keeps its current path as its Target under either layout, and an alias uses the real alias filename. `_PLAN.md` itself is not a row and always stays at `<docs folder>/_PLAN.md`.
- The frozen profile's `layout:` line records the layout for the whole plan. A plan written before the Target column existed has no Target cells and is still valid: the check then falls back to the flat rules. With `layout: categorized` a missing Target is an error, because the folder cannot be guessed.
- After each file is written and self-checked, change its status to `done`. If a file cannot be finished, set `blocked` and say why in the final report.
- Resume: find `_PLAN.md` in the project's docs-like folders (`docs`, `doc`, `documentation`, `wiki`, `adr`, `rfcs`, `specs`, `design`) or at the repository root. If more than one exists, ask which one. Read the plan and use its `Docs folder:` for every write and check, and each row's `Target` for the path to write; do not re-derive either of them. Tell the user "Resuming: <n> done, <m> todo." Skip Steps 1 to 5 and continue at Step 6 with the first `todo` row, using the frozen profile, the root exceptions, and the existing `Approved:` line. The user's earlier approval still holds for the rows in the plan.
- Do not delete an old plan until the user approves a new one.

## 5. Aliases

Catalog names are fixed identifiers. A project may use a different filename for a catalog file when its domain uses another word, or when a doc that covers the same topic already exists under another name.

- Propose the alias in Block 2 as `CATALOG_NAME (as ALIAS.md)`. The user approves it at the gate.
- Record it in the plan's alias map: `CATALOG_NAME.md -> ALIAS.md`.
- The alias is the real filename: cross-references, the index, copy markers (`from:`), and the check script all use it. The report and plan keep the catalog name in the `File` column.
- Never rename or move an existing file. If the equivalent already exists, the alias points to it.

## 6. Parallel writing

Write files one at a time by default. Writers that run at the same time invent their own names for shared things, and the check then has to repair the differences.

Parallel writing is allowed only when the agent supports sub-agents and all of these are true:

- GLOSSARY.md, IDENTITY_MODEL.md, STATE_MACHINES.md, and DATA_CONTRACTS.md (those that are approved) are already written and frozen.
- Each sub-agent gets only its file's catalog row, its entry in `file-specs.md`, and the frozen files.
- The files written in parallel belong to the same batch.
- The main agent runs the consistency scan (Step 7) after all sub-agents finish.

## 7. Protecting existing files

Before Update or Replace touches a file that already has content, protect it, because the previous version may be the only copy of hand-written work:

- **If the project uses git:** the file should be tracked with no uncommitted changes of its own. If it is untracked or has uncommitted changes, say so and ask the user to commit or stash first, rather than writing over something that was never saved.
- **If there is no git, or you cannot tell:** copy the existing file to `<file>.bak` (or `<file>.bak-2` and so on if that already exists) before writing, and mention the backup in the final report.

**AGENTS.md and CLAUDE.md are special, wherever they appear in the project.** Both often carry rules the project's maintainers wrote by hand for AI agents to follow, so:

- They are never Replaced, even when the existing-docs check found them "wrong purpose or stub" (`audit-procedure.md` section 4's action table already encodes this).
- Update means append: add a new, clearly headed section for anything missing (per `file-specs.md`'s AGENTS.md entry), and never remove, reorder, or rewrite a line that was already there. If an existing line looks wrong given what you found in the project, say so in the final report and propose the fix as a question, rather than changing it yourself.
