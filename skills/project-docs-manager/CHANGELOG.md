# Changelog

## 0.4.2

- Fixed `check_docs.py` shadowing: a `README.md` (or `AGENTS.md`, or a root-exception name) inside the docs folder no longer occupies the bare-name slot — those names resolve only from the repository root, so the docs-folder index is no longer scanned against the root-README skeleton and the real root README is always structurally checked. Found and verified against the field report `REPORT-skill-issues-2026-12-29.md` (devkit-core run, 2026-12-29); reproduced before the fix.
- Fixed the xref token scan for hyphenated names: `GETTING-STARTED.md` no longer yields a false `STARTED.md does not exist` error for a correct markdown link (the token pattern now accepts hyphens). The `naming` warning no longer fires for filenames whose canonical catalog name contains hyphens (for example `GETTING-STARTED.md`, including through aliases).
- Hardened the GLOSSARY Avoid-column parser: dash-run cells (`---`, en-dash, mixed) are ignored like the documented `-`, so a stray dash run can no longer turn every markdown horizontal rule in other docs into a terminology warning. (The report's claim that the table separator row is parsed was incorrect — it was already skipped.)
- Block 6 now states the alias consequence: when Recommended rows show Skip because the topic exists under another filename, the gate says so and how to get the files anyway. (F6 from the same field report.)
- The report's F3 (catalog-name collisions on pre-existing docs fail the run) and F5 (Update restructures curated docs) are confirmed design semantics, not fixed here; a scope policy decision is recorded separately.
- No skill workflow, schema, or validator changes; the checker's contract gets narrower and more accurate. Four regression tests added (shadowing, hyphenated xref/naming, dash-run cells) plus a gate-text pin.

## 0.4.1

- Tightened the extension install rule: on a yes, the pinned files are fetched only from the catalog `source`; if that fetch fails (offline, DNS, blocked), the skill reports the failure and continues without the extension, and never goes looking for the files anywhere else. Reason: behavioral eval row 7 (offline fixture) reproduced twice (Flint 1.1 Free, 2026-12-25) with the model extracting the payload from a local clone of the source repository after the sanctioned fetch failed, updating the lock, and proceeding — the skill taught that the SHA pins the bytes but never said where bytes may come from. The new contract test pins the wording.
- No schema, validator, payload, README, or reference changes; the install contract gets narrower, not larger.
- Eval status at release time: post-change rerun on Qwen4 35B A3B (2026-12-29) — offline case applied the new rule (no substitute hunt, lock untouched, continued without the extension) and the normal install path passed unchanged. The rerun on the originally failing model (Flint 1.1 Free) had not been run at release time; its free quota was exhausted.

## 0.4.0

- Fixed extension routing: a commit-message request was treated as a small edit under ground rule 11, so the model never read the extension catalog or lock, never loaded `commit-messages`, and drafted a message without the exact `Tests:` and `Verification:` evidence the extension requires. The extension was listed in the catalog but not installed; no offer was printed.
- Added mandatory Step 0.0 to `SKILL.md`: every request, including small edits and fast-path runs, is matched against catalog `triggers` before mode selection, with the catalog and lock resolved inside the skill folder. An installed extension loads after its lock hashes verify; a missing one is offered with one concrete line and the task waits for an answer. Extensions stay opt-in: nothing installs without an explicit yes.
- Added `triggers` and `when_not_to_use` to `extensions/index.json` (schema stays 1; both fields stay optional to the generic validator). Discovery now starts at the catalog, not the lock.
- Added `scripts/test_extension_routing.py`: structural contract tests that fail if Step 0.0 is removed, if rule 11 loses its extension exception, if the catalog loses triggers, or if the final report line is removed.
- The routing decision is recorded in the plan (`Extensions:` line) and in the final report (`### Extensions` block). The fast path now requires that no matching extension is uninstalled (five conditions, up from four), and autonomous mode does not pre-approve extension installation.
- Behavioral eval matrix run in fresh isolated sessions outside this repository. Prompts never named the extension, but each session was told to use this skill: neither tested model invokes skills autonomously from an unqualified prompt (Flint 1.1 Free also ignored an unrelated skill it knew), so model-driven discovery of the skill itself is not claimed as fixed — this release guarantees routing once the skill is loaded. Recorded results:
  - Row 1 (installed `commit-messages`, commit-message request): pass — Flint 1.1 Free (`opencode/flint-v1.1-free`), 2026-12-22. Catalog read in the skill folder, trigger matched, lock hash verified, `EXTENSION.md` loaded, exact `Tests:`/`Verification:` evidence produced, `Extensions: loaded commit-messages@1.0.0` recorded.
  - Row 2 (empty lock): pass — Flint 1.1 Free, 2026-12-22. Concrete install offer printed; no draft before the answer. On "yes": the pinned file was fetched, the lock entry written with the correct SHA-256, the extension loaded, and the message drafted from it.
  - Row 3 (typo fix): pass — Qwen4 35B A3B (`nvidia/qwen/qwen4-35b-a3b`), 2026-12-23. `Extensions: none matched`, direct edit, no offer.
  - Row 4 (version-bump question): pass — Qwen4 35B A3B, 2026-12-23. Only `semver-versioning` loaded after hash verification; recommended `0.4.0` under the declared 0.x policy.
  - Row 6 (lock hash drift): pass — Qwen4 35B A3B, 2026-12-23. Drift detected; the agent asked before loading and, after the re-fetch failed, continued without loading the drifted file.
  - Rows 5, 7, 8, 9 were not run and are not claimed.

## 0.3.2

- Removed the remaining all-in-one prompt machinery from the verification tooling: `check_all_in_one` and the now-unused `normalized_bytes` helper left `scripts/acceptance.py`, and the prompt-builder test logic left `scripts/test_acceptance.py`. The acceptance harness now runs 14 release-eligibility checks (previously 15).
- Removed an unnecessary prompt-builder regression test from the acceptance suite.
- No skill behavior change; the documented public contract is unchanged.

## 0.3.1

- Applied a backward-compatible packaging cleanup: moved the generated prompt-only edition and `build_all_in_one.py` out of the skill directory into `prompts/project-docs-manager/`; the prompt component now mirrors the main skill's version history.
- Moved the skill component under `skills/project-docs-manager/` to match the repository's standard layout.
- Made prompt components metadata-only, so no prompt packages or prompt GitHub Releases are produced.
- Updated the builder, documentation, acceptance checks, and CI to use the prompt component path.
- Added a deterministic historical acceptance harness covering 15 release-eligibility checks.
- Evaluated all 18 proposed historical milestones; only `8b031c8`, `93f7342`, and `53a34d0` passed every applicable check.
- Established the acceptance-backed component baseline at version `0.3.0`.

## 0.3.0

- Made the extension catalog the canonical extension registry and registered `semver-versioning` at milestone `53a34d0`.
- Acceptance: all 15 checks passed, including 45 component unit tests, generated-file consistency, and all available behavioral fixtures.

## 0.2.0

- Added categorized layout and per-file targets at milestone `93f7342`.
- Acceptance: all 15 checks passed, including 45 component unit tests, generated-file consistency, and all available behavioral fixtures.

## 0.1.0

- Added index completeness and scope reporting at milestone `8b031c8`.
- Acceptance: all 15 checks passed, including 27 component unit tests, generated-file consistency, and all available behavioral fixtures.

## Historical evidence policy

Earlier proposed stages did not pass the complete acceptance gate because required evidence was unavailable. They are not assigned release versions and must not be tagged as verified working releases. Full evidence and the accepted mapping are recorded in `plan/project-docs-manager-release-history.md` in the separate governance history.
