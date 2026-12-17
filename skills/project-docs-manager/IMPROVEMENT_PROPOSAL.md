# Improvement Proposal — Output Location of Generated Docs

> **Status:** Fixes 1–7 implemented. Fix 6 landed on branch `project-docs-manager-categorized-layout`.
> **Problem:** `project-docs-manager` writes generated documentation files flat into the repository root ("nakedly in root") instead of into the project's docs folder.
> **Goal:** every generated doc goes into a docs folder by default; categorized subfolders are available as an option; verification catches layout mistakes.

---

## 1. Observed problem

On a real run of this skill, all 39 generated `.md` files were created directly at the repository root. Only `README.md`, `AGENTS.md`, and `STRUCTURE.md` should have been there. The files had to be moved manually afterwards with `git mv` into a `docs/` tree. This:

- clutters the repository root;
- makes generated docs indistinguishable from hand-written root files;
- conflicts with the skill's own layout rule in `references/diataxis.md` section 6;
- was not caught by the verification step.

---

## 2. Root cause (evidence)

| Source | What it says / does | Why it causes the bug |
|---|---|---|
| `SKILL.md:179` (Step 6) | "Write the approved files in catalog batch order (the Batch column; extras last in batch 9)." | The instruction the model actually follows gives **no destination path**. Bare catalog filenames (e.g. `GLOSSARY.md`) are naturally written to the repo root. |
| `SKILL.md:173` (Step 5) | Create `docs/_PLAN.md` (create the folder if needed, or use the project's existing docs folder). | A `docs/` folder exists before generation, but Step 6 never tells the model to write there. Conflicting signals. |
| `references/diataxis.md:171` (section 6) | "Keep the layout flat: README.md and AGENTS.md at the repository root; all other docs in the existing docs folder, or in `docs/` if there is none. Do not create a folder per type unless the repository already does." | The real output rule is buried in a reference the model may never open. Small models follow `SKILL.md` only. |
| `references/catalog.md:13` | "Batch 1 to 9 files live in the project's docs folder (or the repo root for README.md and AGENTS.md)." | Same: rule is outside the main workflow. |
| `scripts/check_docs.py:320-333` | Scans `docs/` for managed files, but also gathers every `root.rglob("*.md")` into `all_md`. | There is **no dedicated layout check**. Root-written docs are only caught indirectly by completeness, and then only when the plan file is in the expected place with `done` rows. They can pass cross-reference and citation checks. |
| `references/verification.md:39-50` | Ten checks: completeness, terminology, xrefs, contradictions, purity, single source of truth, naming, secrets, grounding, approval. | No "layout" check exists in the checklist, so verification reports PASS on a root-dump. |

---

## 3. Recommendations

### Fix 1 — Add an explicit output path rule to SKILL.md Step 6

In `SKILL.md`, Step 6, before the numbered list, add:

```markdown
**Output path.** Write every approved file to `<docs folder>/<FILE>.md`.
`README.md` and `AGENTS.md` are the only docs written at the project root.
Create `<docs folder>` if it does not exist. Before each write, print the
resolved path you are about to write to (for example `docs/api/API_SPEC.md`).
Never write a managed doc to the repository root.
```

Keep the rest of Step 6 (batch order, copy markers, self-check, status line) unchanged.

### Fix 2 — Define `<docs folder>` once, in Steps 0/5, and reuse it

In `SKILL.md` Step 0 and Step 5, and in `references/modes.md` section 4, define:

```markdown
<docs folder> = an existing docs-like folder (docs, doc, documentation,
wiki, adr, rfcs, specs, design) chosen by the audit; otherwise `docs/`.
```

Use that single value for:

- the plan file: `<docs folder>/_PLAN.md` (instead of the hard-coded `docs/_PLAN.md` at `SKILL.md:107,150,173` and `references/modes.md:90`);
- generation: `<docs folder>/<FILE>.md`;
- verification commands: `--docs <docs folder> --plan <docs folder>/_PLAN.md` (instead of the hard-coded `docs` at `SKILL.md:194-196` and `references/verification.md:34`).

Why: one definition removes the contradiction between a plan inside `docs/` and files written to root.

### Fix 3 — Add a layout check to `scripts/check_docs.py`

Add a new check, labelled `layout`, next to the `naming` check. For every managed file name (catalog + plan rows + aliases), if a file with that name exists anywhere under the project root **outside** `<docs folder>` (except `README.md` and `AGENTS.md` at root), emit an error:

```text
error: layout <FILE>: managed doc written outside <docs folder>
       (found at <path>; expected <docs folder>/<FILE>)
```

Scanning note: the existing `docs_dir.rglob("*.md")` at `scripts/check_docs.py:320` already handles categorized subfolders, so a file at `docs/api/API_SPEC.md` is valid. Only files directly under root (or in non-docs folders) should fail.

Add the new check to the summary counters and to the exit-code rule in `references/verification.md:69` (errors must be fixed; layout errors fail the run).

### Fix 4 — Update `references/verification.md`

- Add a row to the ten-check table (making it eleven):

  | # | Check | By hand | Script part |
  |---|---|---|---|
  | 11 | Layout | Every managed doc is under `<docs folder>`; only `README.md` and `AGENTS.md` are at root. | layout |

- Add `Layout violations: <n>` to the summary block.
- Keep `Overall status: PASS or FAIL` driven by error-level findings.

### Fix 5 — Document the output layout in the skill README

In `README.md`, under "How to use it", add a short section:

```markdown
## Output layout

Generated docs are written to `<docs folder>/` (the project's existing docs
folder, or `docs/`). `README.md` and `AGENTS.md` stay at the repository root.
The default layout is flat; a categorized layout (`docs/api/`,
`docs/architecture/`, ...) can be requested — see `references/diataxis.md`.
```

### Fix 6 — Optional: categorized layout as a documented option

> **Implemented.** The catalog has a Category column for all 41 files, the profile has `layout: flat | categorized` (flat by default, no extra gate question), and the plan has a `Target` column relative to the repository root. A resumed run uses those targets verbatim. Existing files keep their current path, so there is no migration: a categorized run mixes old flat paths with new category folders. `DEPLOYMENT.md` maps to `operations`, `HOWTO_ADD_*` to `implementation`, and any other extra to `extras/`. The checker rejects an unknown layout, a categorized row without a Target, a Target outside the repository, a missing target file, and a Create Target that does not match the layout.

Keep the flat layout as the default (`references/diataxis.md:171` already says so). Add an opt-in `layout` profile key with values `flat` (default) and `categorized`:

- `flat`: `<docs folder>/<FILE>.md` for every managed doc.
- `categorized`: map catalog rows to category folders, for example:

  | Category folder | Files |
  |---|---|
  | `foundation/` | `GLOSSARY.md`, `IDENTITY_MODEL.md`, `CONTEXT.md`, `PROJECT_SPEC.md` |
  | `architecture/` | `ARCHITECTURE.md`, `STATE_MACHINES.md`, `DATA_CONTRACTS.md`, `CAPABILITIES.md`, `DECISIONS.md` |
  | `api/` | `API_SPEC.md`, `MODEL_REGISTRY.md`, `OPENAI_COMPATIBILITY.md`, `PROVIDER_ADAPTER_SPEC.md`, `PROVIDER_CAPABILITY_MATRIX.md` |
  | `lifecycle/` | `ACCOUNT_MANAGER.md`, `SESSION_MANAGER.md`, `TASK_LIFECYCLE.md`, `TASK_SCHEDULER.md`, `REQUEST_LIFECYCLE.md` |
  | `workflows/` | `TOOL_CALLING.md`, `STREAMING.md`, `RESOURCE_MANAGEMENT.md` |
  | `infrastructure/` | `DATABASE_SCHEMA.md`, `ERRORS_AND_RECOVERY.md`, `SECURITY.md`, `PRIVACY.md`, `OBSERVABILITY.md` |
  | `operations/` | `DASHBOARD_SPEC.md`, `CONFIGURATION.md` |
  | `implementation/` | `TESTING.md`, `IMPLEMENTATION_GUIDE.md`, `ARCHITECTURE_CHECKLIST.md`, `ROADMAP.md`, `DEVELOPMENT.md` |

- The plan file records the chosen layout so a resumed run uses the same paths.
- In categorized mode, `00_DOCS_INDEX.md` must use relative links that include the category folder (`api/API_SPEC.md`), so cross-references keep working.
- `check_docs.py` must resolve links against both flat and categorized paths, and the layout check must accept either shape but never the repo root.

### Fix 7 — Regenerate the single-file edition

After editing `SKILL.md` or anything in `references/`, run:

```text
python3 scripts/build_all_in_one.py
```

This updates `project-docs-manager.ALL-IN-ONE.md`; do not edit that output by hand. The same layout rules must appear in both the folder and single-file editions.

---

## 4. Acceptance test

Run the skill on a fresh repository (or a repo with an empty `docs/` folder):

1. Approve generation of a representative doc set (at least `GLOSSARY.md`, `API_SPEC.md`, `ARCHITECTURE.md`, `00_DOCS_INDEX.md`).
2. Assert no managed doc file exists at the repository root, except `README.md` and `AGENTS.md`.
3. Assert every managed doc exists under `<docs folder>/` — flat by default; categorized only when requested.
4. Run `python3 scripts/check_docs.py --docs <docs folder> --plan <docs folder>/_PLAN.md` and require exit 0, including the new `layout` check.
5. Run the same checks in a second pass with `layout: categorized` and confirm relative links in `00_DOCS_INDEX.md` resolve.
6. Confirm `project-docs-manager.ALL-IN-ONE.md` contains the new output-path rule.

---

## 5. Notes / out of scope

- This proposal does not change audit, scoring, evidence tags, Diátaxis purity, gate, or secret-handling rules.
- The skill's "never overwrite silently", "one file at a time", and "no silent Replace" rules stay binding.
- No extension is required; the fix is entirely inside the skill folder.
