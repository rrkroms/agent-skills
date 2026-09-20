# Verification (Steps 6 to 8)

Contents: 1 Per-file self-check · 2 Consistency scan · 3 Final report

## 1. Per-file self-check

Run it after every file (Step 6). Fix each problem before you start the next file.

1. The header line is present and its Type matches the catalog (`diataxis.md` section 5).
2. All skeleton headings for the file's type are present (`diataxis.md` section 4).
3. Every term, enum value, field, and state used in the file is defined in the file, or copied inside copy markers.
4. Every table has all its columns filled (`n/a` only when truly not applicable).
5. Every state is reachable, and has an exit or is marked terminal.
6. There is at least one complete example with realistic values and no `...`.
7. Pseudocode is present for every algorithm from `writing-standards.md` section 5 that the file covers.
8. Every fact has evidence or a tag (`[PLANNED]`, `[PROPOSED]`, `[UNKNOWN: ...]`).
9. The file has no content of another Diátaxis type (compare with the "Never put in it" column).
10. Reference files have a Forbidden section; pluggable parts have Extension points (or `none`); the suggested stack appears only where a technology choice matters.

Then print one status line and mark the file `done` in the plan:

```text
✓ <FILE> · <type> · <n> lines · UNKNOWN: <n> · PLANNED: <n> · PROPOSED: <n>
```

## 2. Consistency scan

Run it after all files are written (Step 7). Fixing one problem can create another, so run it again after each round of fixes (at most three rounds).

With a shell and the skill folder, run the script:

```text
python <skill folder>/scripts/check_docs.py --docs docs --plan docs/_PLAN.md
```

It exits 0 for PASS and 1 for FAIL. Errors must be fixed. Warnings are hints: read each one and fix it or decide it is fine. Without a shell, do the seven checks by hand.

| # | Check | By hand | Script part |
|---|---|---|---|
| 1 | File completeness | Every file in the plan exists and has real content. List the missing ones. | completeness |
| 2 | Terminology | Each GLOSSARY term is used with one meaning. Search the docs for every word in the "Avoid" column. | terminology |
| 3 | Cross-references | Every doc file named in a doc exists. List the broken ones. | xrefs |
| 4 | Contradictions | Compare every copy block with its owner block. Compare any entity, state machine, requirement, or error code that appears in two files. | copies |
| 5 | Diátaxis purity | The header type matches the catalog. The skeleton headings exist. The red flags in `diataxis.md` section 3 do not appear. | header, sections, purity |
| 6 | Single source of truth | Each definition has one owner. Every other copy sits inside markers. | duplicates |
| 7 | Naming and hygiene | Filenames follow the convention. No TBD, TODO, or `...` placeholders. Code fences are balanced. The index lists every doc. | naming, placeholders, fences, index |

Summary (the script prints this; print it by hand if you have no shell):

```text
Total files checked: <n>
Files missing: <n>
Terminology issues: <n>
Broken references: <n>
Contradictions: <n>
Quadrant violations: <n>
Duplicate definitions: <n>
Hygiene issues: <n>
Overall status: PASS or FAIL
```

## 3. Final report

Print this at the end (Step 8):

```text
## Documentation run complete

Mode: <standard | fast | resume> · Preset: <preset>

### Files
Created (<n>): <list>
Updated (<n>): <list>
Replaced (<n>): <list>
Skipped (<n>): <list with the reason for each>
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
<files where you noticed a real secret: file name only, never the value>

### Cleanup
docs/_PLAN.md can be deleted.
```
