# Changelog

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
