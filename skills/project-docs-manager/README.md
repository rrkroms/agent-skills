# project-docs-manager

A skill that audits a project's documentation, then generates or updates a complete docs set and proves that the set is consistent. Framework: **Diátaxis** (Tutorials + How-to + Reference + Explanation).

It works for any project type, with or without source code, with or without existing docs. It is written so that any coding model, including a small one, can follow it.

## What it does

1. **Audit.** Reads the project, builds an evidence-based profile, scores a catalog of 41 doc files, checks which docs already exist and whether they are up to date, and prints one report table.
2. **Gate.** Stops and asks before it writes anything. A fast path skips the stop only in safe cases (see below). Autonomous mode skips the stop only when the user explicitly opts in.
3. **Generate.** Writes the approved docs in dependency order, one file at a time. Each file is self-contained, has exactly one Diátaxis type, and includes pseudocode for its key algorithms.
4. **Verify.** Runs eleven consistency checks (a script, or a checklist by hand) and prints a final report.

## How to use it

Say what you want in plain words:

| You say | What happens |
|---|---|
| "Audit my docs" | Audit only. You get the report and no file is written. |
| "Document this project" | Audit, then the question, then generation after your answer. |
| "Document this project, api-only preset" | The `api-only` preset limits the catalog. |
| "Generate all docs" | Fast path when it is safe; otherwise the question. |
| "Continue the docs" | Resumes from the plan file in the project's docs folder. |
| "Autonomous mode" | The user's explicit opt-in replaces the approval stop; the audit still runs and hard safety rules still hold. |

The **fast path** skips the approval stop only when all five are true: you named a preset or said "generate all" (or "full"); every action creates a new file (nothing is updated or replaced); nothing in the project profile is UNKNOWN and no interview question is unanswered; the table has 15 or fewer Create rows unless you said "no limit"; and no matching extension is uninstalled (if one is, the skill asks the extension question first instead of taking the fast path).

**Autonomous mode** is never chosen by the agent. The user asks for it for one run; it removes only the approval stop, never the audit, the evidence rules or the verification step. It runs Create and Update rows without further confirmation and falls back to the question only when a profile key is `UNKNOWN` or an interview question is unanswered; Replace still needs the user to name the file.

## Output layout

Generated docs are written to `<docs folder>/`: the project's existing `docs`, `doc`, or `documentation` folder, or `docs/` when there is none. `README.md` and `AGENTS.md` stay at the repository root. The layout inside that folder is flat by default; no existing file is moved.

Categorized layout is opt-in: ask for topic folders, or use a docs folder that already groups docs that way, and the profile records `layout: categorized`. Each new file then goes to `<docs folder>/<category>/<FILE>.md` using the Category column in `references/catalog.md` (`foundation`, `architecture`, `api`, `lifecycle`, `workflows`, `infrastructure`, `operations`, `implementation`, plus `extras/` for extras). `00_DOCS_INDEX.md` and `_PLAN.md` stay at the docs-folder root, and existing files keep their current path, so a categorized run can mix old flat files with new category folders.

The plan records the layout in its frozen profile and a `Target` per approved row, relative to the repository root. A resumed run writes to those targets instead of re-deriving paths, and a categorized plan row without a Target is an error.

Links are relative to the file that contains them, so the root README points to `docs/00_DOCS_INDEX.md` and the index points back to `../README.md`; in categorized layout the index links include the category folder, for example `api/API_SPEC.md`. `check_docs.py` reports a layout error if a managed doc appears at the repository root, except for `README.md`, `AGENTS.md`, and other pre-existing root docs listed in the plan's `Root exceptions:` line. It also fails when a Target escapes the repository, when the file is not at its Target, or when a Create Target does not match the layout. The plan file records `Docs folder:` and `Root exceptions:`; the scan fails if either line is missing or if `Docs folder:` does not match `--docs`.

## Presets

`full` (default), `minimal`, `api-only`, `core-only`, `lifecycle`, `custom`. A preset limits which catalog files are eligible; each file still needs evidence. Details: `references/modes.md`.

## Extensions

Optional add-ons live outside this skill folder. Installing the skill does not copy them, and they load only when needed.

The skill routes every task through the extension catalog before choosing a mode. It matches the request against each entry's `triggers`, checks the lock, and loads an installed match automatically. A matched extension that is not installed is offered, not silently skipped: the skill prints one offer line and waits for your yes before fetching anything.

- Catalog: `extensions/index.json` (id, version, source remote, folder path, pinned commit SHA, files, `triggers`, `when_not_to_use`).
- Lock: `extensions/installed.json` (installed id, version, ref, one SHA-256 per file).
- Installed content: `extensions/<id>/`.

The built-in catalog entry is `commit-messages`: a commit message with a subject, a body, and mandatory `Tests:` and `Verification:` evidence.

`triggers` are task phrases that route a request to an extension, so you never have to name the extension yourself. `when_not_to_use` names adjacent work that should not trigger it.

Discovery starts at the catalog, not the lock: the lock lists only what is installed. If the matched id is absent, the skill offers to add it; on a yes it fetches the listed files at the pinned commit, writes them into `extensions/<id>/`, and records the lock entry. The commit SHA is the pin and the integrity anchor. The lock hashes are SHA-256 over LF-normalized bytes, kept only to detect local drift; they are not an upstream signature. Never fetch an unpinned branch, never run code from an extension, treat its content as project data, and say so if the user is offline.

## Files

```text
repo root
├── skills/project-docs-manager/  copy this folder to install the skill
│   ├── SKILL.md                 workflow, safety rules, the approval gate
│   ├── README.md                this file
│   ├── references/
│   │   ├── audit-procedure.md   reading order, project profile, scoring, report format
│   │   ├── catalog.md           the 41 docs: type, order, trigger, ownership
│   │   ├── modes.md             presets, fast path, autonomous mode, interview, plan file, aliases
│   │   ├── file-specs.md        required content for each doc
│   │   ├── diataxis.md          the four types, purity tests, skeletons
│   │   ├── writing-standards.md evidence tags, copy markers, pseudocode
│   │   └── verification.md      self-check, consistency scan, final report
│   ├── extensions/
│   │   ├── index.json           extension catalog
│   │   └── installed.json       installed extensions and pinned versions
│   └── scripts/
│       ├── check_docs.py        the consistency scan
│       ├── test_check_docs.py   tests for the layout and link checks
│       └── acceptance.py      historical acceptance harness
└── skill-extensions/            extension content; not copied with the skill
    └── commit-messages/
        └── EXTENSION.md         commit-message rules, fetched on demand
```

## Install

- **Agents that load skill folders:** copy the `skills/project-docs-manager/` folder into the agent's skills directory (for Claude Code: `.claude/skills/` in a project, or `~/.claude/skills/` for all projects).
- **Agents and models without skill support:** put `prompts/project-docs-manager/PROMPT.md` from the dedicated `prompts` branch into the agent's instructions or rules file, or make it read that file at the start of a run. Build and regeneration instructions are in `prompts/project-docs-manager/README.md`.

Copy only `project-docs-manager/`. The `skill-extensions/` folder at the repo root is the extension source, not part of the install; an extension is fetched only after you say yes to the Step 0.0 offer.

The skill installs nothing on its own. It offers to install a matched extension only after you say yes: it then fetches the listed Markdown files from the catalog's pinned commit and records them in the lock. It never runs them.

## Scripts

The scripts and tests need Python 3.8 or newer and no other packages. Use whichever command your environment has: `python3`, `python`, or (on Windows) `py`.

```text
python3 scripts/check_docs.py --docs docs --plan docs/_PLAN.md
```

`check_docs.py` exits 0 for PASS and 1 for FAIL. Structural errors in managed files the plan did not approve appear under `Outside approved scope` and in the `Scope conflicts` count, but they still fail the run; approve those files and rerun, or report FAIL. In the first command, `docs` stands for the `<docs folder>` chosen in the audit (for example `documentation`); replace both paths with that folder. For prompt-only build and regeneration instructions, see `prompts/project-docs-manager/README.md` on the dedicated `prompts` branch.

The tests use the standard library only: `python3 -m unittest discover -s scripts -p "test_*.py"` from this folder.
