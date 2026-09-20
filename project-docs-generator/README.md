# project-docs-generator

A skill that audits a project's documentation, then generates or updates a complete docs set and proves that the set is consistent. Framework: **Diátaxis** (Tutorials + How-to + Reference + Explanation).

It works for any project type, with or without source code, with or without existing docs. It is written so that any coding model, including a small one, can follow it.

## What it does

1. **Audit.** Reads the project, builds an evidence-based profile, scores a catalog of 41 doc files, checks which docs already exist and whether they are up to date, and prints one report table.
2. **Gate.** Stops and asks before it writes anything. A fast path skips the stop only in safe cases (see below).
3. **Generate.** Writes the approved docs in dependency order, one file at a time. Each file is self-contained, has exactly one Diátaxis type, and includes pseudocode for its key algorithms.
4. **Verify.** Runs seven consistency checks (a script, or a checklist by hand) and prints a final report.

## How to use it

Say what you want in plain words:

| You say | What happens |
|---|---|
| "Audit my docs" | Audit only. You get the report and no file is written. |
| "Document this project" | Audit, then the question, then generation after your answer. |
| "Document this project, api-only preset" | The `api-only` preset limits the catalog. |
| "Generate all docs" | Fast path when it is safe; otherwise the question. |
| "Continue the docs" | Resumes from `docs/_PLAN.md`. |

The **fast path** skips the approval stop only when all three are true: you named a preset or said "generate all"; every action creates a new file (nothing is updated or replaced); and nothing in the project profile is UNKNOWN.

## Presets

`full` (default), `api-only`, `core-only`, `lifecycle`, `custom`. A preset limits which catalog files are eligible; each file still needs evidence. Details: `references/modes.md`.

## Files

```text
project-docs-generator/
├── SKILL.md                     workflow, safety rules, the approval gate
├── README.md                    this file
├── references/
│   ├── audit-procedure.md       reading order, project profile, scoring, report format
│   ├── catalog.md               the 41 docs: type, order, trigger, ownership
│   ├── modes.md                 presets, fast path, interview, plan file, aliases
│   ├── file-specs.md            required content for each doc
│   ├── diataxis.md              the four types, purity tests, skeletons
│   ├── writing-standards.md     evidence tags, copy markers, pseudocode
│   └── verification.md          self-check, consistency scan, final report
└── scripts/
    ├── check_docs.py            the consistency scan
    └── build_all_in_one.py      builds the single-file edition
```

## Install

- **Agents that load skill folders:** copy the `project-docs-generator/` folder into the agent's skills directory (for Claude Code: `.claude/skills/` in a project, or `~/.claude/skills/` for all projects).
- **Agents and models without skill support:** put `project-docs-generator.ALL-IN-ONE.md` into the agent's instructions or rules file, or make it read that file at the start of a run.

Nothing in this skill installs or downloads anything.

## Scripts

Both scripts need Python 3.8 or newer and no other packages.

```text
python scripts/check_docs.py --docs docs --plan docs/_PLAN.md
python scripts/build_all_in_one.py
```

`check_docs.py` exits 0 for PASS and 1 for FAIL. Run `build_all_in_one.py` after you edit `SKILL.md` or anything in `references/`, so the single-file edition never drifts.
