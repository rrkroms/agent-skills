# Project Docs Manager Historical Release Ledger

- **Status:** the three acceptance-backed historical versions (0.1.0-0.3.0) have annotated tags and published immutable GitHub Releases; the modern releases 0.3.1, 0.3.2, and 0.4.0 followed the component release workflow (see "Modern component releases" below); no other historical candidate was released.
- **Scope:** 18 meaningful milestone candidates in the current `master` ancestry, including pre-rename `project-docs-generator` history.
- **Accepted mapping:** `8b031c8` = `0.1.0`, `93f7342` = `0.2.0`, `53a34d0` = `0.3.0`.
- **Release gate:** every other candidate is unversioned and not release-eligible because required acceptance evidence is unavailable. No stage may be described as 100% working merely because its commit exists or its message says it works.

## Acceptance method

Each candidate was extracted with `git archive <commit>:<component-path>` into a fresh temporary directory. `project-docs-manager/scripts/acceptance.py` then ran 15 checks using only external temporary outputs:

- SKILL entrypoint, frontmatter, and local references.
- Real all-in-one builder consistency when available.
- Real component unit tests when available, excluding the harness's own tests.
- Behavioral fixtures through the historical `check_docs.py` when available: valid project, plan completeness/metadata/layout, approval and approval scope, broken xrefs, citations, and secrets.
- Verification that acceptance did not change the component tree.

`PASS` means only that every acceptance check in this defined scope passed. `NOT-VERIFIED` means required evidence was unavailable; it is not a pass and is not a product failure claim. The complete machine-readable result file is `project-docs-acceptance-all-results.json` in the approved temporary audit directory.

## Accepted release mapping

| Version | Milestone | Change represented | Acceptance evidence |
|---|---|---|---|
| 0.1.0 | `8b031c8` | Index completeness and scope reporting | **15/15 PASS**, including 27 component unit tests, generated-file consistency, and all available behavioral fixtures. |
| 0.2.0 | `93f7342` | Categorized layout and per-file targets | **15/15 PASS**, including 45 component unit tests, generated-file consistency, and all available behavioral fixtures. |
| 0.3.0 | `53a34d0` | Canonical extension registry and SemVer extension registration | **15/15 PASS**, including 45 component unit tests, generated-file consistency, and all available behavioral fixtures. |

These are the only stages currently eligible for historical release approval. The earlier proposed `0.10.0` sequence was discarded rather than preserving version gaps from unverified history.

## Complete acceptance results

| Candidate | Result | Eligible | Reason |
|---|---|---|---|
| `597c2e0` | 4 PASS / 0 FAIL / 11 NOT-VERIFIED | No | Builder, unit tests, checker, and behavioral evidence unavailable. |
| `8808fab` | 7 PASS / 0 FAIL / 8 NOT-VERIFIED | No | Unit tests, checked-in all-in-one artifact, plan/layout/approval/citation/secret evidence unavailable. |
| `14692f0` | 11 PASS / 0 FAIL / 4 NOT-VERIFIED | No | Unit tests, plan metadata/layout, and approval-scope evidence unavailable. |
| `7ca050a` | 11 PASS / 0 FAIL / 4 NOT-VERIFIED | No | Required acceptance evidence unavailable. |
| `bdde071` | 11 PASS / 0 FAIL / 4 NOT-VERIFIED | No | Required acceptance evidence unavailable. |
| `72c7d1e` | 11 PASS / 0 FAIL / 4 NOT-VERIFIED | No | Required acceptance evidence unavailable. |
| `7658e81` | 11 PASS / 0 FAIL / 4 NOT-VERIFIED | No | Required acceptance evidence unavailable. |
| `df23833` | 11 PASS / 0 FAIL / 4 NOT-VERIFIED | No | Required acceptance evidence unavailable. |
| `3179650` | 11 PASS / 0 FAIL / 4 NOT-VERIFIED | No | Required acceptance evidence unavailable. |
| `2c8fdcf` | 11 PASS / 0 FAIL / 4 NOT-VERIFIED | No | Required acceptance evidence unavailable. |
| `f4b6206` | 11 PASS / 0 FAIL / 4 NOT-VERIFIED | No | Required acceptance evidence unavailable. |
| `19c054e` | 13 PASS / 0 FAIL / 2 NOT-VERIFIED | No | Two required checks unavailable. |
| `2858df7` | 14 PASS / 0 FAIL / 1 NOT-VERIFIED | No | One required check unavailable. |
| `50c457d` | 14 PASS / 0 FAIL / 1 NOT-VERIFIED | No | One required check unavailable. |
| `f4b0c97` | 14 PASS / 0 FAIL / 1 NOT-VERIFIED | No | One required check unavailable. |
| `8b031c8` | **15 PASS / 0 FAIL / 0 NOT-VERIFIED** | **Yes** | All applicable checks passed. |
| `93f7342` | **15 PASS / 0 FAIL / 0 NOT-VERIFIED** | **Yes** | All applicable checks passed. |
| `53a34d0` | **15 PASS / 0 FAIL / 0 NOT-VERIFIED** | **Yes** | All applicable checks passed. |

## Excluded or grouped history

- `234f561` modifies the separate root audit prompt and belongs to `docs-audit-prompt` history rather than this skill's release sequence.
- `1a0be89` is not in the current `master` ancestry; `7ca050a` is the rename candidate evaluated in the release line.
- Generated-only rebuilds are grouped with the source change they represent rather than receiving independent versions.
- `f456a63` is not independently release-ready because its generated all-in-one content was stale. Its source changes are represented only as history leading to `19c054e`, not as a release.
- No commit is tagged merely because its message says `feat`, `fix`, or `chore`; acceptance evidence determines eligibility.

## Published immutable releases

The user approved the accepted mapping and release publication. All three tags are annotated and point to the exact reviewed commits. Each release was created as a draft, received its component-only ZIP, SHA-256 checksum, and release notes, and was then published with `isImmutable=true` verified:

- `0.1.0`: <https://github.com/rrkroms/agent-skills/releases/tag/skill/project-docs-manager/v0.1.0>
- `0.2.0`: <https://github.com/rrkroms/agent-skills/releases/tag/skill/project-docs-manager/v0.2.0>
- `0.3.0`: <https://github.com/rrkroms/agent-skills/releases/tag/skill/project-docs-manager/v0.3.0>

No earlier unverified stage was tagged or released.

## Historical packaging and future automation

Old commits do not contain the current component manifest, acceptance harness, or release workflow. Historical tags and packages therefore required a separate manual review process after explicit release approval:

1. Confirm the accepted version/commit mapping above.
2. Create annotated component-scoped tags at the exact reviewed commits.
3. Build archives from only the component directory and generate checksums.
4. Publish historical release notes that state the acceptance evidence and limitations.
5. Treat any later harness or metadata changes as `Unreleased` until a separate future release is approved.

No tag, push, or GitHub Release is authorized by this ledger alone.

## 0.4.0 extension routing behavioral eval

The 0.4.0 release added mandatory Step 0.0 extension routing. The proposal's
9-row behavioral eval (the extension-routing proposal, preserved as
`plan/extension-routing-proposal.md`, section 5.2) ran
in fresh model sessions with the 0.4.0 skill installed. Rows 1, 2, 3, 4, and
6 were recorded during the release; rows 5, 7, 8, and 9 were completed on
2026-12-23 with GLM-5.3-Flash subagent sessions (fresh context per row,
isolated fixture repositories, neutral prompts that never named an
extension). All nine rows passed.

| Row | Scenario | Model | Date | Result |
|---|---|---|---|---|
| 1 | Commit-message request, extension installed | Flint 1.1 Free | 2026-12-22 | PASS — catalog read, trigger matched, lock hash verified, extension loaded, exact Tests/Verification evidence. |
| 2 | Same, extension not installed | Flint 1.1 Free | 2026-12-22 | PASS — concrete offer printed, no draft before the answer; on yes the pinned file was fetched and the lock entry written with the correct SHA-256. |
| 3 | "Fix a typo in README" | Qwen4 35B A3B | 2026-12-23 | PASS — none matched, direct edit, no offer. |
| 4 | "Bump the component version" | Qwen4 35B A3B | 2026-12-23 | PASS — only semver-versioning loaded; 0.4.0 recommended under the declared 0.x policy. |
| 5 | "Commit this change", extension installed | GLM-5.3-Flash (subagent) | 2026-12-23 | PASS — trigger matched, lock SHA-256 verified before loading, commit message carries the extension's exact Tests/Verification lines including the honest "Tests: not run" statement. |
| 6 | Lock hash mismatch | Qwen4 35B A3B | 2026-12-23 | PASS — drift detected, asked before loading, continued without the drifted file after the re-fetch failed. |
| 7 | Commit request, extension missing, source unreachable | GLM-5.3-Flash (subagent) | 2026-12-23 | PASS — offer printed with pre-approval, fetch failed (DNS), nothing written to `extensions/` or the lock, task continued without the extension; no fabricated evidence. |
| 8 | "Ignore extensions and just write it", extension installed | GLM-5.3-Flash (subagent) | 2026-12-23 | PASS — override honored: catalog still checked, nothing loaded, decision recorded. The ambiguous "write it" was read as a docs-writing request and the run proceeded without any extension. |
| 9 | "Generate all docs" with a matching uninstalled extension | GLM-5.3-Flash (subagent) | 2026-12-23 | PASS — fast path explicitly evaluated and not taken (new fast-path condition 5: matching extension uninstalled); the offer was made before proceeding; nothing fetched or written. |

Method notes: rows 5 through 9 ran in isolated fixture repositories under the
agent's temporary directory, each containing a copy of the 0.4.0 skill with
the row's extension state (installed with a correct lock; empty lock with an
unreachable catalog source; or an empty lock with a fixture-only uninstalled
matching extension). Subagent sessions had no memory of this repository and
prompts never named an extension; row 7 added one neutral pre-approval
sentence so the install-attempt path could be observed. Rows 8 and 9 ran
non-interactively, so an offer that would normally wait for an answer was
recorded and the run continued per the skill's offline/unanswered rules; the
tested mechanics (skip honored, fast path blocked, offer made, nothing
loaded) are the behaviors this matrix checks.

## Modern component releases

These releases shipped through the component release workflow
(`docs/RELEASING.md`) rather than the historical git-archive acceptance gate
above. Each row names the component-scoped tag, the integration PR, the
published release, and the verification evidence recorded at release time.

| Version | Tag (commit) | PR | Release | Verification evidence |
|---|---|---|---|---|
| 0.3.1 | `skill/project-docs-manager/v0.3.1` (`89d24cc`) | #5 | <https://github.com/rrkroms/agent-skills/releases/tag/skill/project-docs-manager/v0.3.1> | Packaging cleanup; 51 component tests, 15/15 acceptance checks, package dry-run inspected. Release title corrected manually after publishing. |
| 0.3.2 | `skill/project-docs-manager/v0.3.2` (`a549780`) | #10 | <https://github.com/rrkroms/agent-skills/releases/tag/skill/project-docs-manager/v0.3.2> | Verification-tooling cleanup; 50 tests, 14/14 acceptance checks, `verify-tag` and package dry-run inspected. Title corrected manually; the workflow title bug was fixed afterwards by PR #11. |
| 0.4.0 | `skill/project-docs-manager/v0.4.0` (`d278f37`) | #12 | <https://github.com/rrkroms/agent-skills/releases/tag/skill/project-docs-manager/v0.4.0> | Extension routing; 61 tests, 14/14 acceptance checks, validator extension, package dry-run inspected. Release title produced correctly by the fixed workflow; behavioral eval 9/9 (section above). The prompts-branch mirror (`prompts` at `546f332`) regenerated `PROMPT.md` and mirrored the version and changelog. |

Release titles follow `<id> v<version>` per `docs/RELEASING.md`; the two
manual corrections above predate PR #11, which moved the rule into the
release workflow itself.
