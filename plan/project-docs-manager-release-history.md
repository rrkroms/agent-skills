# Project Docs Manager Historical Release Ledger

- **Status:** proposed for review; no historical tags or releases have been created.
- **Scope:** verified meaningful milestones in the current `master` ancestry, including pre-rename `project-docs-generator` history.
- **Versioning:** local initial-development `0.x` sequence. New backward-compatible capabilities and incompatible initial-development contract changes increment MINOR; backward-compatible fixes and instruction corrections increment PATCH. The incompatible-change rule is local policy, not an official SemVer requirement.
- **Current proposed baseline:** `0.10.0` at the governance release commit containing this manifest and changelog.

## Verification method

Each milestone was extracted with `git archive <commit>:<component-path>` into a unique temporary directory. Available checks were run against that archived content, not the current working tree. Early commits without a test suite are marked **limited verification** rather than claiming tests passed.

For early all-in-one files, a raw mismatch caused only by CRLF/LF conversion was accepted only when normalized content matched exactly. `f456a63` had substantive generated drift and is therefore grouped into the later verified `19c054e` milestone rather than tagged separately.

## Milestone ledger

| Version | Milestone commit | Grouped commits and rationale | Verification evidence |
|---|---|---|---|
| 0.1.0 | `597c2e0` | `abe50be` initial skill; `597c2e0` README. Initial documented baseline. | **Limited:** SKILL/README present and readable. No build script or unit tests at this stage. |
| 0.2.0 | `8808fab` | Modular references, checker, and builder. | **Limited:** build completed; no committed all-in-one artifact or unit tests at this stage. |
| 0.2.1 | `14692f0` | Review-gap corrections and generated all-in-one artifact. | **Limited:** no unit tests; rebuilt all-in-one content matches after newline normalization. |
| 0.3.0 | `7ca050a` | Rename `project-docs-generator` to `project-docs-manager`; initial-development invocation/path contract change. | **Limited:** no unit tests; normalized all-in-one content matches. |
| 0.4.0 | `bdde071` | Extension library infrastructure. | **Limited:** no unit tests; normalized all-in-one content matches; extension JSON/schema valid. |
| 0.5.0 | `72c7d1e` | `cad34d2` commit-message extension content; `72c7d1e` registration. | **Limited:** no unit tests; normalized all-in-one content matches; extension JSON/schema valid. |
| 0.6.0 | `7658e81` | Opt-in autonomous mode. | **Limited:** no unit tests; normalized all-in-one content matches; extension JSON/schema valid. |
| 0.6.1 | `df23833` | `593ddf8` catalog repoint; `df23833` immutable refs and canonical hashes. | **Limited:** no unit tests; normalized all-in-one content matches; extension JSON/schema valid. |
| 0.6.2 | `3179650` | Autonomous create/update behavior correction. | **Limited:** no unit tests; normalized all-in-one content matches; extension JSON/schema valid. |
| 0.6.3 | `2c8fdcf` | `9bb1340` extension content relocation; `2c8fdcf` catalog repin. | **Limited:** no unit tests; normalized all-in-one content matches; extension JSON/schema valid. |
| 0.6.4 | `f4b6206` | `0aa880d`, `4091642`, `30d4eeb`, `cb442a2`, `f4b6206`: review, build, scan, and documentation corrections. | **Limited:** no unit tests; all-in-one byte comparison matches; extension JSON/schema valid. |
| 0.7.0 | `19c054e` | `a444090`, `f456a63`, `3158c28`, `ae31d5c`, `16eb372`, `ef1d1e2`, `19c054e`: managed docs-folder layout plus root layout and cross-reference validation. | 11 tests passed; all-in-one byte comparison matches; extension JSON/schema valid. The intermediate `f456a63` generated drift is corrected by this milestone. |
| 0.7.1 | `2858df7` | `4d62c1d` plan docs-folder/root-exception requirements; `2858df7` generated rebuild. | 16 tests passed; all-in-one byte comparison matches; extension JSON/schema valid. |
| 0.7.2 | `50c457d` | `d69b603` verification evidence documentation; `50c457d` generated rebuild. | 16 tests passed; all-in-one byte comparison matches; extension JSON/schema valid. |
| 0.7.3 | `f4b0c97` | Root exception scan correction. | 17 tests passed; all-in-one byte comparison matches; extension JSON/schema valid. |
| 0.8.0 | `8b031c8` | Index completeness and scope reporting. | 27 tests passed; all-in-one byte comparison matches; extension JSON/schema valid. |
| 0.9.0 | `93f7342` | `fb69f18`, `f9cd9ee`, `93f7342`: categorized layout and per-file targets. | 45 tests passed; all-in-one byte comparison matches; extension JSON/schema valid. |
| 0.10.0 | `53a34d0` | Canonical extension registry and SemVer extension registration. | 45 tests passed in an independent rerun of the archived suite; all-in-one byte comparison matches; extension JSON/schema valid. An earlier audit-harness timeout was not treated as a product failure. |

## Excluded or grouped history

- `234f561` modifies the separate root audit prompt, not the component directory; it belongs to `docs-audit-prompt` history rather than this skill's release sequence.
- `1a0be89` is not in the current `master` ancestry; `7ca050a` is the verified rename milestone in the release line.
- Generated-only rebuilds are grouped with the source change they represent rather than receiving independent versions.
- `f456a63` is not independently release-ready because its generated all-in-one content was stale. Its source changes are included in verified `0.7.0` at `19c054e`.
- No commit is tagged merely because its message says `feat`, `fix`, or `chore`; the table records actual archived verification.

## Historical packaging and future automation

Old commits do not contain `component.json`, the current changelog, or the release workflow. Historical tags and packages therefore require a separate manual review process after this ledger is approved:

1. Confirm the version/commit mapping.
2. Create annotated component-scoped tags at exact reviewed commits.
3. Build archives from only `project-docs-manager` (or the pre-rename component path after review) and generate checksums.
4. Publish historical release notes that state the actual evidence and limitations.
5. Tag the current manifest baseline `0.10.0` through the normal automated process.

No tag, push, or GitHub Release is authorized by this ledger alone.
