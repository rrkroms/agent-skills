# Modes, presets, and the plan file

Contents: 1 Presets · 2 Fast path · 3 No-source interview · 4 Plan file and resume · 5 Aliases · 6 Parallel writing

## 1. Presets

A preset is a filter on the scored catalog. Files outside the preset get Relevance `Outside preset` and Action Skip. Files inside the preset are still scored by evidence: a file that scores Optional or Not applicable is not generated. 00_DOCS_INDEX.md and README.md are in every preset. A preset never forces a file that has no evidence.

| Preset | Files (catalog names) |
|---|---|
| `full` (default) | Every catalog file is eligible. |
| `api-only` | 00_DOCS_INDEX, GLOSSARY, IDENTITY_MODEL, API_SPEC, MODEL_REGISTRY, OPENAI_COMPATIBILITY, DATA_CONTRACTS, ERRORS_AND_RECOVERY, README |
| `core-only` | 00_DOCS_INDEX, GLOSSARY, IDENTITY_MODEL, CONTEXT, PROJECT_SPEC, ARCHITECTURE, STATE_MACHINES, DATA_CONTRACTS, CAPABILITIES, DECISIONS, README |
| `lifecycle` | 00_DOCS_INDEX, GLOSSARY, IDENTITY_MODEL, STATE_MACHINES, ACCOUNT_MANAGER, SESSION_MANAGER, TASK_LIFECYCLE, TASK_SCHEDULER, REQUEST_LIFECYCLE, README |
| `custom` | The files the user lists, plus 00_DOCS_INDEX and README. If the user gave no list, ask once: "Which files do you want?" |

If a project uses aliases, map the preset names to the aliases.

## 2. Fast path

The fast path is a shortcut through the approval gate. Normally the skill stops after the report and asks. On the fast path it goes straight from the report to writing.

It applies only when all three conditions are true:

1. The user named a preset or said "generate all", "full", or "everything" in the request. That is the user's yes.
2. Every action in the table is Create or Skip. Nothing is updated or replaced, so nothing that exists can be changed.
3. No profile key is `UNKNOWN`, and no interview question is unanswered. The skill understood the project.

If even one condition is false, use the standard question. The fast path never applies in audit-only mode, in resume mode, or for a monorepo.

On the fast path, still print Blocks 1 to 5. In place of Block 6, print:

```text
Fast path: <the three reasons>. Writing now.
```

Examples:

- The docs folder is empty and the user says "generate all docs". The fast path applies.
- The repo has an old README.md and the audit says Update. The fast path does not apply: the skill asks first.
- The user says "document this project" with no preset. The fast path does not apply: the skill asks first.

## 3. No-source interview

Use it when `source_code` is `no`, or the user says the project is new. Ask all questions in one message, at most 8, with short choices where you can. An unanswered question becomes `UNKNOWN`.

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

The plan file is the only file written before generation starts (Step 5). Its default path is `docs/_PLAN.md`; use the project's existing docs folder if there is one. It lets a fresh session continue after the context resets, and it tells the check script which files to expect.

Format:

```text
# Docs plan
> Progress checklist for the project-docs-generator skill. Safe to delete when finished.

Mode: standard · Preset: full · Created: <date if you know it>

## Profile (frozen)
<the profile lines from Step 1>

## Alias map
<one line per alias, or "none">
PROVIDER_ADAPTER_SPEC.md -> PLUGIN_INTERFACE_SPEC.md

## Files
| # | File | Type | Action | Status |
|---|------|------|--------|--------|
| 1 | GLOSSARY.md | Reference | Create | todo |
| 2 | PROJECT_SPEC.md | Explanation | Create | todo |
```

Rules:

- One row for every approved file, in catalog batch order, extras last. Status is `todo`, `done`, or `blocked`.
- After each file is written and self-checked, change its status to `done`. If a file cannot be finished, set `blocked` and say why in the final report.
- Resume: read the plan. Tell the user "Resuming: <n> done, <m> todo." Skip Steps 1 to 5 and continue at Step 6 with the first `todo` row, using the frozen profile. The user's earlier approval still holds for the rows in the plan.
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
