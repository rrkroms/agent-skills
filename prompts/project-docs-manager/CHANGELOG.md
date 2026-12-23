# Changelog

This generated prompt edition follows `project-docs-manager` versions. It does not have an independent version history. `PROMPT.md` is generated from the corresponding skill commit and must not be edited by hand.

## 0.4.0

- Mirrored the main skill's extension-routing fix at version `0.4.0`.
- Regenerated `PROMPT.md` from `project-docs-manager` at commit `70f0e7a6754ba107f83a06456ceffb3cfe7ed876`. The edition now carries the mandatory Step 0.0 extension routing (catalog triggers, lock check, install offer, load decision), the five-condition fast path, the `Extensions:` plan line and final-report block, and the catalog `triggers`/`when_not_to_use` metadata described in the reference sections.
- This prompt component stays metadata-only: no release tag, package, or GitHub Release.

## 0.3.2

- Mirrored the main skill's verification-tooling cleanup at version `0.3.2`: the skill's acceptance harness now runs 14 release-eligibility checks (previously 15) after the all-in-one prompt machinery and an unnecessary prompt-builder regression test were removed from the skill's verification scripts.
- No skill behavior change; the documented public contract is unchanged, and this generated edition was not regenerated for this version — the next regeneration (at `0.4.0`) carried the same content forward. This prompt component stays metadata-only: no release tag, package, or GitHub Release.

## 0.3.1

- Mirrored the main skill's backward-compatible packaging cleanup at version `0.3.1`.
- Made this prompt component metadata-only: it has no release tag, package, or GitHub Release.

## 0.3.0

- Moved the prompt-only edition out of the skill directory and into this dedicated prompt component.
- Generated `PROMPT.md` from `project-docs-manager` at commit `53a34d067c78882c7203edfb53641a7ff242fb13`.
- Moved `build_all_in_one.py` into this prompt component and added a build guide in `README.md`.
- Corrected the builder's default source path and added regression coverage for the default invocation; 51 component tests and 15/15 acceptance checks passed.

## 0.2.0

- Historical prompt-edition baseline corresponding to categorized layout at commit `93f73425302d2ab3dc9d49a7fabb44990b610e8b`.

## 0.1.0

- Historical prompt-edition baseline corresponding to index completeness and scope reporting at commit `8b031c840db6d3845348a1616d61a9f0a6f2174c`.
