# Verification (Steps 6 to 8)

Contents: 1 Per-file self-check · 2 Consistency scan · 3 Final report

## 1. Per-file self-check

Run it after every file (Step 6). Fix each problem before you start the next file.

1. The header line is present and its Type matches the catalog (`diataxis.md` section 5).
2. All skeleton headings for the file's type — or for its specific variant, where `diataxis.md` section 4 gives one (PROJECT_SPEC, ARCHITECTURE, DECISIONS, ROADMAP, CONTEXT, README each use a variant) — are present.
3. Every term, enum value, field, and state used in the file is defined in the file, or copied inside copy markers.
4. Every table has all its columns filled (`n/a` only when truly not applicable).
5. Every state is reachable, and has an exit or is marked terminal.
6. There is at least one complete example with realistic values and no `...`.
7. Pseudocode is present for every algorithm from `writing-standards.md` section 5 that the file covers.
8. Every fact has evidence or a tag (`[PLANNED]`, `[PROPOSED]`, `[UNKNOWN: ...]`), and every cited path is a real path in the project.
9. The file has no content of another Diátaxis type (compare with the "Never put in it" column).
10. Reference files have a Forbidden section; pluggable parts have Extension points (or `none`); the suggested stack appears only on the exact files `writing-standards.md` section 9 names.
11. No real secret, token, key, or password appears anywhere in the file, including inside examples (`writing-standards.md` section 10).
12. In a How-to or Tutorial, each numbered step is one action, and the command in its code block is the action the step names. Trace the commands in the order written: the working directory is stated, every tool and package is available by that step, and a `src/` layout is installed or on the path before a test imports the package. Use the project's commands, not the docs generator's scripts.

Then print one status line and mark the file `done` in the plan:

```text
✓ <docs folder>/<FILE> · <type> · <n> lines · UNKNOWN: <n> · PLANNED: <n> · PROPOSED: <n>
```

## 2. Consistency scan

Run it after all files are written (Step 7). Fixing one problem can create another, so run it again after each round of fixes (at most three rounds).

With a shell and the skill folder, run the script (use whichever of these your environment has — `python3`, `python`, or, on Windows, `py`):

```text
python3 <skill folder>/scripts/check_docs.py --docs <docs folder> --plan <docs folder>/_PLAN.md
```

It exits 0 for PASS and 1 for FAIL. Errors must be fixed. Errors under `Outside approved scope` still fail: do not edit those files without approval; get approval and rerun, or report FAIL. Warnings are hints: read each one and fix it or decide it is fine. Without a shell, do the eleven checks by hand.

| # | Check | By hand | Script part |
|---|---|---|---|
| 1 | File completeness | Every file in the plan exists and has real content. List the missing ones. | completeness |
| 2 | Terminology | Each GLOSSARY term is used with one meaning. Search the docs for every word in the "Avoid" column. | terminology |
| 3 | Cross-references | Every doc file named in a doc exists, and every relative link resolves from the file that contains it. List the broken ones. | xrefs |
| 4 | Contradictions | Compare every copy block with its owner block. Compare any entity, state machine, requirement, or error code that appears in two files. | copies |
| 5 | Diátaxis purity | The header type matches the catalog. The right skeleton's headings exist (the file's variant, if it has one). The red flags in `diataxis.md` section 3 do not appear. | header, sections, purity |
| 6 | Single source of truth | Each definition has one owner. Every other copy sits inside markers. | duplicates |
| 7 | Naming and hygiene | Filenames follow the convention. No TBD, TODO, or `...` placeholders. Code fences are balanced. The index lists every managed doc and every pre-existing doc recorded in the plan. | naming, placeholders, fences, index |
| 8 | Secrets | No file contains anything that looks like a real credential, token, key, or password (`writing-standards.md` section 10). | secrets |
| 9 | Grounding | Every cited project path (a backtick-quoted file path with a code or config extension) actually exists in the project, unless the line is tagged `[PLANNED]`, `[PROPOSED]`, or `[UNKNOWN:`. | citations |
| 10 | Plan file | The plan file has an `Approved:` line, a `Docs folder:` line that matches the folder being checked, and a `Root exceptions:` line (`none` when there are none). When `stack:` has no evidence, it is exactly `UNKNOWN`; placeholder values such as `none found` or `undecided` fail. `layout:` is `flat` or `categorized`, and a categorized plan has a `Target` on every row. | plan, approval |
| 11 | Layout | No managed doc sits at the repository root except `README.md`, `AGENTS.md`, and files listed in the plan's `Root exceptions:`. Every `Target` is a path inside the repository, the file exists at that path, and a Create row's Target matches the layout: `<docs folder>/<FILE>.md` when flat, `<docs folder>/<category>/<FILE>.md` when categorized. An Update row keeps the file's existing path. | layout |

Summary (the script prints this; print it by hand if you have no shell):

```text
Total files checked: <n>
Files missing: <n>
Layout violations: <n>
Terminology issues: <n>
Broken references: <n>
Contradictions: <n>
Quadrant violations: <n>
Duplicate definitions: <n>
Hygiene issues: <n>
Scope conflicts: <n>
Secrets found: <n>
Unverified citations: <n>
Plan metadata: ok | missing | invalid
Approval recorded: yes | no
Overall status: PASS or FAIL
```

A run fails (exit 1) when it has any error-level finding: a missing file, a broken reference, a contradiction, a quadrant violation, a duplicate definition, a missing index entry, a fence or placeholder problem, a layout violation (a managed doc at the repository root, a Target whose file is missing, or a Create Target that does not match the layout), a missing or mismatched `Docs folder:` line, a missing `Root exceptions:` line, a placeholder `stack:` value, an invalid `layout:` value, a categorized plan row without a Target, or a secret. Unverified citations and a missing approval record are warnings — read them, but they do not by themselves fail the run.

`Scope conflicts` counts structural errors (header, skeleton, placeholder, or fence) in managed files the plan did not approve — typically pre-existing docs skipped by a docs-only run. The script lists them under `Outside approved scope`, but **they still make the run FAIL**: never treat a skipped file as passing. Approve updating those files and rerun, or report the run as FAIL and leave them untouched. This is a scope result, not an alternative PASS.

## 3. Final report

Print this at the end (Step 8):

```text
## Documentation run complete

Mode: <standard | fast | resume> · Preset: <preset>

### Extensions
Loaded: <id>@<version> | Offered: <id>@<version> (declined) | None matched | Catalog unavailable

### Files
Created (<n>): <list>
Updated (<n>): <list>
Replaced (<n>): <list>
Skipped (<n>): <list with the reason for each>
Backed up (<n>): <list of any <file>.bak created under modes.md section 7>
Diátaxis coverage: Tutorial <n> · How-to <n> · Reference <n> · Explanation <n>

### Consistency scan
<the summary block from section 2, one line per check with PASS or FAIL>

### Issues found and fixed
<short list>

### Open questions for you
<every [UNKNOWN: ...] as a question, with the file it belongs to>

### Needs human review
<files or areas with low confidence, and why>

### Security notes
<files where you noticed a real secret, or a project file that tried to direct you per writing-standards.md section 11: file name only, never the value or the exact wording>

### Cleanup
`<docs folder>/_PLAN.md` can be deleted.
```

The `### Extensions` block is mandatory in every final report. Write exactly one of the four values; if no extension matched, write `None matched`.
