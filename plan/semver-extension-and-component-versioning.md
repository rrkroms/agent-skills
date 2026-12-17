# Plan: Standalone SemVer Extension and Component Versioning

- **Status:** All current repository stages are complete, including acceptance-backed historical releases and external GitHub enforcement. Only the future installation mechanism and later DevKit migration remain undecided.
- **Saved:** 2026-12-15
- **Updated:** 2026-12-15 after the local `project-docs-manager` and `master` integration merges
- **Repository:** `agent-skills`
- **Proposed extension:** `skill-extensions/semver-versioning/`
- **Proposed integration base:** `origin/master`

This document records the proposed design so it can be reviewed before any branch, extension, commit, tag, or release is created.

## 1. Goals

1. Create a standalone, reusable Semantic Versioning extension.
2. Make the extension consumable by `project-docs-manager` and by other skills, agents, prompts, applications, and tools.
3. Version each independently consumable repository component independently.
4. Use official Semantic Versioning 2.0.0 rules without presenting repository-specific conventions as official SemVer requirements.
5. Keep release content reproducible through immutable Git revisions and per-component release archives.
6. Establish an architecture that can grow without requiring separate repositories or repository-wide version bumps.

## 2. Non-goals for the initial extension change

The initial extension change will not:

- Reorganize existing component directories.
- Adopt Nx, Lerna, Changesets, npm, or another ecosystem-specific release tool.
- Modify `project-docs-manager` in the same path-limited branch.
- Migrate the existing `commit-messages` extension unless separately approved.
- Create a component release, Git tag, GitHub Release, or catalog entry before the required review and immutable commit exist.
- Introduce fixed versions across unrelated components.
- Treat a prompt version as a guarantee of deterministic model output.

## 3. Decisions proposed for approval

### 3.1 Component release unit

Each independently consumable skill, agent, prompt, or extension owns:

```text
component.json       # Stable identity, type, version, and entrypoint
CHANGELOG.md         # Component-specific release history
```

A component's `component.json` is the source of truth for its version. A central catalog may index that metadata later, but must not silently disagree with it.

### 3.2 Independent versions by default

Changing one component does not require a version bump for unrelated components.

Use a fixed or coordinated release group only when components genuinely must be released together. The meaning of any such group must be defined explicitly rather than assuming that tools use words such as "fixed" identically.

### 3.3 Component-scoped tags

Use this repository convention:

```text
skill/<id>/v<version>
agent/<id>/v<version>
extension/<id>/v<version>

Prompt components are metadata-only and are never tagged, packaged, or published as GitHub Releases.
```

Examples:

```text
skill/project-docs-manager/v1.2.0
agent/github-settings-auditor/v0.1.0
extension/semver-versioning/v0.1.0
```

These tags and the `v` prefix are repository conventions, not requirements of SemVer. A tag still points to a repository commit; the component-scoped name identifies the release, and the release process packages only the selected component.

Component IDs must be stable and must never be reused for a different component.

### 3.4 Immutable releases

- Never move, reuse, or mutate a published version or tag.
- Publish a correction as a new version.
- Build each release archive from only the corresponding component directory.
- Let consumers pin an immutable commit SHA in addition to recording a semantic version.

SemVer communicates compatibility intent; the commit pin provides reproducible source selection. They serve different purposes.

## 4. Branch decision required before implementation

There are two possible meanings of a dedicated `skill-extensions` branch.

### Option A — Path-limited normal branch (recommended)

Create a normal short-lived branch from `origin/master`, proposed as:

```text
skill-extensions-semver
```

The branch contains the complete repository, but every change made for this task is restricted to:

```text
skill-extensions/
```

Advantages:

- Normal pull-request and merge behavior.
- No deletion commits for unrelated components.
- CI can test the extension in the complete repository context.
- Cross-component integration remains straightforward.

### Option B — Component-only tree

Match the repository's existing component-branch pattern by making the branch tip contain only `skill-extensions/` and deleting other directories.

Disadvantages:

- The deletion commits can accidentally remove other components during a later merge.
- Merges require special path-preservation handling.
- CI and cross-component testing become harder.
- The approach becomes increasingly risky as more components are added.

**Implementation must wait until Option A or Option B is explicitly selected. This plan recommends Option A.**

Whichever option is selected, implementation must preserve the current `project-docs-manager-categorized-layout` work and unrelated untracked files. The extension branch must be based on `origin/master`, not on the current feature branch, so unrelated feature commits are not included.

## 5. Standalone SemVer extension

### 5.1 Proposed files

```text
skill-extensions/
└── semver-versioning/
    ├── EXTENSION.md
    ├── component.json
    └── CHANGELOG.md
```

Only `EXTENSION.md` is required as runtime instruction content. `component.json` and `CHANGELOG.md` are source and release metadata.

### 5.2 Initial manifest

```json
{
  "schema": 1,
  "id": "semver-versioning",
  "type": "extension",
  "version": "0.1.0",
  "entrypoint": "EXTENSION.md"
}
```

The proposed initial version is `0.1.0` because the extension is new and its contract has not yet proven stable. Under official SemVer, `0.y.z` denotes initial development and should not be considered stable. Version `1.0.0` should declare the stable public contract.

### 5.3 `EXTENSION.md` required sections

The extension should be self-contained, Markdown-only, and organized into the following sections.

#### Purpose and use cases

Use the extension when:

- Assigning a component's first version.
- Selecting a MAJOR, MINOR, or PATCH bump.
- Reviewing a proposed version bump.
- Preparing a component release.
- Checking version, changelog, and Git-tag agreement.
- Documenting component versioning or release policy.

Do not use it to infer compatibility solely from commit size, prompt-wording diff size, or a commit-message label.

#### Official sources and authority

Cite:

- [Semantic Versioning 2.0.0](https://semver.org/spec/v2.0.0.html)
- [Official SemVer specification source](https://github.com/semver/semver/blob/master/semver.md)

Clearly separate:

1. Normative SemVer 2.0.0 rules.
2. This repository's additional conventions.
3. Adaptation guidance for AI components, which is not part of official SemVer.

#### Official SemVer essentials

For stable versions with MAJOR greater than zero:

- Increment **PATCH** for backward-compatible bug fixes.
- Increment **MINOR** for new backward-compatible public functionality and for deprecation of public functionality.
- Increment **MAJOR** for backward-incompatible public-contract changes.
- Reset PATCH to zero when incrementing MINOR.
- Reset MINOR and PATCH to zero when incrementing MAJOR.
- Once a versioned package is released, do not modify its contents under that same version.

Also cover:

- Normal `X.Y.Z` syntax and numeric ordering.
- Initial development with `0.y.z`.
- The significance of `1.0.0` as the stable public-contract declaration.
- Prereleases such as `1.0.0-rc.1`.
- Build metadata such as `1.0.0+build.5`.
- The rule that build metadata is ignored for version precedence.
- The fact that `v` belongs to the local tag format, not the manifest version.

The extension should link to the official grammar and precedence rules rather than reproducing them incorrectly or incompletely.

#### Public contract for AI components

Official SemVer requires software using it to declare a public API, which may be documented. For skills, agents, prompts, and extensions, the extension should define the relevant documented public contract as potentially including:

- Invocation names and commands.
- Required and optional inputs.
- Output formats and artifact schemas.
- Configuration.
- Tool and dependency interfaces.
- Error behavior.
- Explicitly guaranteed workflow behavior.

The exact contract must be identified for the component being versioned. Do not invent a stable contract that the component has not declared.

#### AI-component change classification after 1.0.0

| Change | Proposed classification |
|---|---|
| Clarify wording while preserving the public contract | PATCH |
| Correct behavior that contradicts the documented contract without expanding it | PATCH |
| Add an optional backward-compatible workflow or input | MINOR |
| Deprecate supported public functionality | MINOR |
| Rename a required command incompatibly | MAJOR |
| Remove or incompatibly change a required input | MAJOR |
| Make an incompatible output-schema change | MAJOR |

A large prompt rewrite is not automatically MAJOR, and a one-word edit is not automatically PATCH. Consumer compatibility determines the classification.

#### Reproducibility and evaluation limits

State explicitly that:

- A component version does not guarantee identical model output.
- Model, provider, harness, tools, temperature, retrieval data, and evaluation configuration can affect behavior independently.
- A version number communicates intent; tests and evaluations provide evidence.
- Relevant dependencies and evaluation conditions must be recorded separately when reproducibility matters.

#### Release decision procedure

1. Identify the component and its last released version.
2. Read its declared public contract.
3. Compare the candidate against the last release, not only the latest commit.
4. Collect all changes included in the candidate.
5. Select the highest required bump across those changes.
6. Apply only one version bump from the previous release, not one bump per commit.
7. Update `component.json` and `CHANGELOG.md` consistently.
8. Run component tests and applicable evaluations.
9. Verify the proposed tag matches the component type, ID, and version.
10. Package only the component directory after approval.

#### Anti-patterns and safety

Include rules against:

- Guessing a bump without knowing the previous release and public contract.
- Deriving a release solely from the size of a text diff.
- Replacing a released artifact under the same version.
- Moving or reusing tags.
- Bumping unrelated components.
- Treating build metadata as a compatibility constraint.
- Claiming tests or evaluations ran when they did not.
- Creating commits, tags, pushes, or releases without the host repository's required approval.

### 5.4 Initial changelog

`CHANGELOG.md` should begin with an `0.1.0` section describing the initial extension only after that release content is approved. While the extension remains unreleased, the document may use an `Unreleased` section and move the approved entries into `0.1.0` during release preparation.

## 6. Implementation stages

### Stage 0 — Finish and integrate the current `project-docs-manager` work

Do not mix the categorized-layout changes, this repository-wide plan, and the new SemVer extension into one branch or commit.

Recommended sequence:

**Repository integration record for 2026-12-15:** the component feature was integrated into `project-docs-manager` with `--no-ff`, producing merge commit `4c7d9e5` with parents `8b031c8` and `93f7342`. The component was then integrated into local `master` with another deliberate `--no-ff` merge, producing `33f84d2` with parents `fad790a` and `4c7d9e5`. The integrated component tree matches `project-docs-manager`; `project-aware-model-recommender`, `prompts`, and `skill-extensions` are preserved. Neither integration has been pushed.

**Required merge convention:** use `--no-ff` for component integration merges so the Git graph retains the visible two-parent branch link. Do not substitute a fast-forward merge unless the user explicitly requests it for that merge. After every integration merge, verify the commit's two parents and inspect the graph.

1. On `project-docs-manager-categorized-layout`, review the completed diff and run the existing `project-docs-manager` tests and generated-file consistency checks.
2. Keep unrelated files, including the untracked `.gitignore` and this repository-wide plan, out of the categorized-layout commit unless separately reviewed and approved.
3. After explicit merge approval, merge `project-docs-manager-categorized-layout` into the `project-docs-manager` component branch with `--no-ff`, creating a real two-parent merge commit even when fast-forwarding is possible. Do not reset or rewrite an earlier merge unless separately approved.
4. After separate merge approval, integrate the updated `project-docs-manager` component branch into `master` with `--no-ff` and the repository's path-preserving integration process.
5. During the `master` integration, verify that `project-aware-model-recommender`, `prompts`, `skill-extensions`, and other shared paths are preserved. The component-only branch must not delete them from the integrated repository.
6. Run the applicable component and integrated-repository checks on the result before any push.
7. Push branches only with explicit approval, then create the SemVer extension branch from the updated `origin/master` so later consumer integration uses the latest `project-docs-manager` content.

This repository-wide plan should ultimately be reviewed and committed separately on `master` or a repository-governance branch, not hidden inside the categorized-layout feature commit.

### Stage 1 — Create and verify the extension

**Implementation record for 2026-12-15:** the user selected a component-only branch named `skill-extensions`, initial version `0.1.0`, and no migration of `commit-messages`. Setup commit `bec391e` retained only `skill-extensions/` as tracked top-level content; extension commit `efd75c2d7ce56baabfda8f6aab988e549214c838` added `EXTENSION.md`, `component.json`, and `CHANGELOG.md`. The existing extension is unchanged, validation passed, and the branch was pushed to matching `origin/skill-extensions` commit `efd75c2`. A deliberate `--no-ff` integration created `master` merge commit `4b2b5ce2eb2a544c82c274e66e0b4fe7f2cf3a6e` with parents `33f84d2` and `efd75c2`; only the three extension files changed, all pre-existing paths were preserved, and local and remote `master` now match at `4b2b5ce`.

Preconditions:

- Select branch Option A or Option B.
- Confirm the initial version, proposed as `0.1.0`.
- Confirm the Git mutation immediately before creating the branch.
- Preserve current work and unrelated untracked files.

Tasks:

1. Create the selected branch from `origin/master`.
2. Add `skill-extensions/semver-versioning/EXTENSION.md`.
3. Add its `component.json` and `CHANGELOG.md`.
4. Review the extension against official SemVer 2.0.0.
5. Validate JSON syntax and required metadata.
6. Check that `0.1.0` is valid SemVer and matches the manifest/changelog state.
7. Check the official-source links.
8. Inspect the complete diff for unrelated changes.
9. Under Option A, verify that every changed path is under `skill-extensions/`.
10. Report all checks honestly; do not claim validation that was not run.

No commit, tag, push, or release is implied by file creation. Each requires the applicable explicit approval.

### Stage 2 — Integrate with `project-docs-manager` separately

**Implementation record for 2026-12-15:** registration commit `53a34d067c78882c7203edfb53641a7ff242fb13` added the pinned `0.1.0` catalog entry and made `extensions/index.json` the canonical, complete registry in `SKILL.md`. `README.md` was left unchanged; operational rules belong in `SKILL.md`, not README. The all-in-one file was regenerated for that generic rule only. Existing tests passed (45/45), the generated file matched its rebuild, the pinned remote payload matched, and its LF-normalized SHA-256 was verified as `sha256:d181a04a5c7f9647363011950733d7e439f7b66657265a2e8435fade70882f09`. A deliberate `--no-ff` integration created `master` merge commit `fe41d43614e0939b8361610f1f1be0bd20edde6e` with parents `4b2b5ce` and `53a34d0`. Local and remote `master`, `project-docs-manager`, and `skill-extensions` all match their intended commits.

This stage must not be mixed into a branch whose changes are restricted to `skill-extensions/`.

Precondition:

- The extension content has an approved immutable commit SHA.

Tasks:

1. Add a `semver-versioning` entry to `project-docs-manager/extensions/index.json`.
2. Record the extension ID, version, source repository, path, immutable commit SHA, and `EXTENSION.md` as the runtime file.
3. Do not fetch a moving branch reference.
4. Do not add `component.json` or `CHANGELOG.md` to the runtime payload unless the extension-loading contract is deliberately expanded.
5. Treat `extensions/index.json` as the canonical, complete registry. Keep the operational registration rule in `SKILL.md` (and repository-wide rules in `AGENTS.md` when added), not in `README.md`; README is explanatory documentation, not a rules file. Never add per-extension lists to either document. Future extension registrations require only an `index.json` change.
6. Regenerate `project-docs-manager.ALL-IN-ONE.md` only when generic `SKILL.md` or reference content changed, not for a routine catalog-only registration. A one-time regeneration is allowed when replacing previously hardcoded extension lists with the generic catalog rule.
7. Run existing `project-docs-manager` tests and extension-catalog checks.
8. Test installation from the pinned commit and verify the installed lock entry and LF-normalized SHA-256 hashes.

Conceptual catalog entry:

```json
{
  "id": "semver-versioning",
  "version": "0.1.0",
  "description": "Apply Semantic Versioning 2.0.0 to independently versioned components.",
  "source": "https://github.com/rrkroms/agent-skills.git",
  "path": "skill-extensions/semver-versioning",
  "ref": "<immutable-extension-commit-sha>",
  "files": [
    "EXTENSION.md"
  ]
}
```

### Stage 3 — Establish persistent repository rules

Add later, with review:

```text
AGENTS.md                      # Short mandatory instructions for AI coding agents
docs/RELEASING.md              # Detailed release procedure
schemas/component.schema.json  # Machine-readable manifest contract
scripts/validate_components.py # Deterministic repository validation
```

`AGENTS.md` must contain the short, non-negotiable workflow near the top:

- Read `AGENTS.md` before changing repository content; read `docs/RELEASING.md` before preparing a release.
- Give every skill, agent, prompt, and extension its own `component.json` and `CHANGELOG.md`.
- Treat `component.json` as the component-version source of truth.
- Version components independently using the approved SemVer extension and repository policy.
- Do not change or bump unrelated components.
- Use only the approved component-scoped tag format.
- Never reuse, move, or delete a published tag.
- Use `--no-ff` for component integration merges and verify the two-parent graph link; do not fast-forward unless explicitly requested for that merge.
- Do not create commits, merges, tags, pushes, or releases without the required explicit approval.
- Run `python scripts/validate_components.py` and applicable component tests before finishing changes.
- Report checks honestly and never claim an unrun check passed.

`docs/RELEASING.md` must define the complete repeatable procedure:

1. Identify the component and previous release.
2. Compare the release candidate with that previous release.
3. Select and review the SemVer bump using the public contract.
4. Update the manifest and component changelog.
5. Run validation, tests, and applicable evaluations.
6. Confirm the clean release revision and required approvals.
7. Create the component-scoped tag through the approved release process.
8. Verify tag, type, ID, and manifest-version agreement.
9. Build and inspect the component-only release archive.
10. Publish the release and checksums through the approved workflow.
11. Update consumers separately with the new version and immutable revision.

`schemas/component.schema.json` must define required metadata, allowed component types, valid entrypoint data, and SemVer syntax. `scripts/validate_components.py` must check the schema, unique IDs, paths, entrypoints, and catalog consistency where applicable. Legacy components need an explicit migration or temporary allowlist; validation must not silently ignore them.

`AGENTS.md` should point to detailed documentation rather than duplicating it. Repository instructions provide guidance; required CI checks provide enforcement for accepted changes.

For harnesses actually used that do not automatically read `AGENTS.md`, add only small supported discovery files. Official documentation confirms native root `AGENTS.md` support for OpenCode and GitHub Copilot coding agent, so those need no duplicate adapter. Use `CLAUDE.md` with `@AGENTS.md` for Claude Code and `GEMINI.md` with `@./AGENTS.md` for Gemini CLI; these are real imports, not prose requests to read a file.

Do not duplicate the complete rules across adapters, and do not assume that a model or harness supports a discovery file without verifying its documentation. If a harness has no repository-instruction support, the user or session bootstrap must explicitly supply `AGENTS.md`.

### Stage 4 — Add release automation and enforcement when justified

Potential later additions:

```text
.github/workflows/validate.yml
.github/workflows/release.yml
scripts/release_component.py
catalog.json                  # Optional; preferably generated or checked for drift
```

Pull-request enforcement should:

- Run manifest validation and applicable component tests.
- Detect changed components and run their relevant checks.
- Fail invalid component metadata, missing required files, or catalog drift.
- Be required by the protected-branch ruleset before merging into `master`.
- Treat local hooks as optional convenience, never as the only enforcement.

Release enforcement should:

- Trigger only for approved component-scoped release tags or an explicit reviewed release dispatch.
- Validate tag, component type, ID, and manifest-version agreement.
- Require an appropriate component changelog entry.
- Resolve the component path from reviewed metadata rather than a model-invented path.
- Build an archive named `<id>-<version>.zip` containing only that component, with one clear top-level `<id>/` directory.
- Inspect the archive file list to prove that no unrelated component or secret-bearing file is included.
- Generate checksums and attach the archive, checksums, and component changelog to the matching component-scoped GitHub Release.
- Prevent tag updates and deletion through GitHub rulesets where practical, and restrict release-tag creation to authorized maintainers or the release workflow.
- Publish only after the required approval and never move an existing release tag.

CI cannot stop a model from making a local mistake, but required server-side checks can prevent that mistake from becoming an accepted merge or published release. Do not adopt this machinery before the basic manifest and release conventions are agreed.

## 7. Lessons from established monorepo tooling

The following findings come from official project documentation.

| Project | Relevant model | Tag example | Useful lesson for this repository |
|---|---|---|---|
| Changesets | Independent by default for ungrouped packages; optional fixed and linked groups | `package-name@1.2.3` | Explicit change-intent files can drive reviewable versions, changelogs, tags, and releases; publishing to npm is optional |
| Nx Release | Fixed groups by default, independent projects, and mixed release groups | `{projectName}@{version}` for independent releases | Different component groups can have different release policies; use per-project changelogs for independent releases |
| Lerna | Fixed/locked and independent modes | `package-name@version` in independent mode | Tooling can automate versions and changelogs, but fixed/independent terminology and behavior must be checked rather than assumed |
| Go multi-module repositories | Each module is an independent release unit within one repository | `module1/v1.2.3` for a subdirectory module | A path-qualified tag can identify a component release even though Git tags point to repository commits |

### Architectural conclusions

1. Make each independently consumable asset its own release unit.
2. Default to independent versioning and opt into coordinated groups deliberately.
3. Keep tags globally unique through component identity.
4. Keep canonical changelogs with their components.
5. Separate reviewable version preparation from publishing.
6. Model dependencies explicitly when one component consumes another.
7. Use immutable pins for consumers even when semantic versions are present.
8. Add Changesets-style pending release files only if concurrent contributions make manual release planning difficult.
9. Do not install JavaScript-centric release tooling solely to version this Markdown/Python repository.

## 8. Long-term repository policy

### Version preparation

- Record component changes as work proceeds.
- Select a version bump by comparing the release candidate with the previous release.
- Apply one bump per component per release.
- Review version and changelog changes before tagging.

### Dependencies

When an agent, skill, prompt, or extension consumes another component:

- Record the dependency and its expected compatible version or version range where appropriate.
- Record an immutable source revision for reproducible installation.
- Define when dependency updates require a dependent component release.
- Test supported dependency combinations rather than assuming SemVer proves compatibility.

### Branches and tags

- Use `master` as the integration branch.
- Prefer short-lived, path-limited feature and release branches.
- Do not create permanent branches for individual versions.
- Use tags and immutable release archives to preserve releases.
- Avoid component-only deletion commits unless the existing component-tree workflow is deliberately retained.

### Repository-wide releases

Do not maintain a repository-wide component version by default. If a complete collection is later distributed as one bundle, give that bundle its own identity and manifest mapping each included component to its exact version and immutable revision.

## 9. Acceptance criteria

### Extension acceptance

- [ ] The branch strategy is explicitly selected.
- [ ] The extension is based on `origin/master` without unrelated feature commits.
- [ ] `skill-extensions/semver-versioning/EXTENSION.md` is standalone and reusable.
- [ ] Official SemVer rules are sourced from `semver.org` and distinguished from local conventions.
- [ ] AI-specific compatibility rules are identified as adaptations, not official SemVer requirements.
- [ ] `component.json` is valid and contains the expected ID, type, version, and entrypoint.
- [ ] The initial version is explicitly approved.
- [ ] The changelog state agrees with whether the extension is unreleased or released.
- [ ] The extension contains no executable payload.
- [ ] No unrelated component content is changed.
- [ ] Every executed validation and its result is reported accurately.

### Consumer integration acceptance

- [ ] The catalog points to an immutable extension commit SHA.
- [ ] Catalog version and path match the extension source.
- [ ] Only intended runtime files are fetched.
- [ ] Existing `project-docs-manager` documentation remains accurate.
- [ ] Generated artifacts are rebuilt through the existing process when required.
- [ ] Installation, lock hashes, and existing tests are verified where applicable.

### Future architecture acceptance

- [ ] Each component has a stable, unique identity.
- [ ] Independent components release independently.
- [ ] Tags cannot collide across component types or IDs.
- [ ] Component changelogs are canonical.
- [ ] Release archives contain only their intended components.
- [ ] Required CI rejects invalid manifests and release metadata.
- [ ] Repository instructions do not depend on a model remembering a previous session.

## 10. Review decisions

The implementation review resolved the initial decisions as follows:

1. **Branch model:** Option B, component-only tree, using the dedicated branch name `skill-extensions`; no folder-only history rewrite.
2. **Initial extension version:** `0.1.0`.
3. **Existing extension migration:** leave `commit-messages` unchanged and migrate it separately if needed.
4. **Integration topology:** use deliberate `--no-ff` component integration merges with two-parent graph verification.
5. **Next stage:** add persistent repository-governance instructions and deterministic validation separately, followed by release automation when justified.
6. **Installation mechanism:** deferred for a future decision. Do not add `install_component.py` or a version-installation registry now, and do not assign installation responsibility to DevKit. DevKit is only for private governance data.
7. **Historical releases:** create tags and packages only after the relevant acceptance evidence passes and the user approves the exact release ledger; limited evidence must not be described as 100% working.

## 11. Official references

### SemVer

- [Semantic Versioning 2.0.0 specification](https://semver.org/spec/v2.0.0.html)
- [Official SemVer repository specification](https://github.com/semver/semver/blob/master/semver.md)

### Changesets

- [Configuration](https://changesets.dev/guide/config)
- [Fixed packages](https://changesets.dev/guide/fixed-packages)
- [Linked packages](https://changesets.dev/guide/linked-packages)
- [Versioning and publishing](https://changesets.dev/guide/versioning-and-publishing)
- [Beyond npm](https://changesets.dev/guide/beyond-npm)

### Nx Release

- [Release groups](https://nx.dev/docs/guides/nx-release/release-groups)
- [Independent project releases](https://nx.dev/docs/guides/nx-release/release-projects-independently)
- [Release management](https://nx.dev/docs/features/manage-releases)
- [File-based version plans](https://nx.dev/docs/guides/nx-release/file-based-versioning-version-plans)

### Lerna

- [Versioning and publishing](https://lerna.js.org/docs/features/version-and-publish#versioning-strategies)
- [Configuration](https://lerna.js.org/docs/api-reference/configuration#version)

### Go

- [Modules, packages, and versions](https://go.dev/ref/mod#modules-packages-and-versions)
- [Multiple modules in one repository](https://go.dev/doc/modules/managing-source#sourcing-multiple-modules-in-a-single-repository)
- [Publishing modules](https://go.dev/doc/modules/publishing#publishing-steps)
- [Module release workflow](https://go.dev/doc/modules/release-workflow)

## 12. Current implementation record

As of 2026-12-15:

- `master` is integrated and pushed at `04513af33e5557f07e0662925c13787ae12960b1` after PR #7 merged with a two-parent merge commit.
- The first component validation workflow passed at `e08e290`: <https://github.com/rrkroms/agent-skills/actions/runs/49604201299>. Post-merge validation also passed at `a901be5`: <https://github.com/rrkroms/agent-skills/actions/runs/49626931936>.
- PR #2 upgraded both workflows to `actions/checkout@v7` and `actions/setup-python@v7`, which officially use Node 24. Its merged validation run passed with no annotations: <https://github.com/rrkroms/agent-skills/actions/runs/49713670169>.
- PR #3's post-merge validation passed with no annotations: <https://github.com/rrkroms/agent-skills/actions/runs/49868063110>.
- PR #5's post-merge validation passed with no annotations: <https://github.com/rrkroms/agent-skills/actions/runs/50046657986>.
- PR #7's post-merge validation passed with no annotations: <https://github.com/rrkroms/agent-skills/actions/runs/50152224753>.
- GitHub's update-branch merge temporarily brought component paths into `component-infrastructure`; cleanup commit `5305ef1` restored the exact infrastructure-only tree without reset or force-push. The governance rule now forbids merging `master` into dedicated component branches and requires a dedicated integration branch instead.
- `prompts/project-docs-manager/` now owns the generated `PROMPT.md`, `scripts/build_all_in_one.py`, and a build guide in `README.md`; the main skill retains only its source and verification tools. The prompt component's version mirrors the main skill. PR #3 merged at `99be1bb175450411d9870afa1f94c3779f9d68c9`, with the default builder source-path fix, 51 component tests passing, and 15/15 acceptance checks passing.
- PR #5 at `89d24ccec7a8531ec714b793e7440a215c4c7f32` made prompt components metadata-only: prompt tags are null, prompt packaging is rejected even by component ID, and the `prompt/**` workflow trigger is removed. Both linked components are `0.3.1`; SemVer extension and its consumer pin remain at `0.1.0`, with no `0.2.0` change retained.
- PR #6 at `42577d73c27adfbe1c2fcc28590c0bc8d1a4760a` moved both skills under `skills/`, removed `prompts/` from `master` while preserving prompt components on the dedicated `prompts` branch, and regenerated the catalog with four non-prompt components and zero legacy assets.
- PR #7 at `04513af33e5557f07e0662925c13787ae12960b1` standardized release titles as `<id> v<version>` and removed the obsolete prompt-only generated-edition CI step from `master`.
- `project-aware-model-recommender` is committed at `a5ddb44f8723113b2942c3dc95635dbeeb468da8` with 101 tests passing.
- `skill-extensions` is committed at `45742d23ade0b67322f0f27b69ca717e3497b2a9` with its existing extension payload unchanged.
- `prompts` is committed at `5cfd036933cb0a2e8de7c98030953dc87079612a` with four 100% content-preserving prompt moves and initial `0.1.0` manifests.
- `component-infrastructure` includes the original tooling through `9fa7e06`, the Node 24 update through `0ac9434`, and ownership-restoring cleanup at `5305ef1`; 32 isolated utility tests pass after cleanup.
- The integrated catalog contains seven versioned components and keeps `project-docs-manager` explicitly legacy pending stronger acceptance evidence.
- Every component integration into `master` used a deliberate two-parent `--no-ff` merge and preserved unrelated paths.
- `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, and `plan/` belong only in separate orphan storage. Component metadata belongs on its related component branch, never in that orphan storage.
- The acceptance harness is committed at `6c4520e`; the acceptance-backed `0.3.0` baseline is committed at `91a41bf` on `project-docs-manager`.
- The accepted historical mapping is `8b031c8` = `0.1.0`, `93f7342` = `0.2.0`, and `53a34d0` = `0.3.0`; all earlier candidates remain unversioned because required acceptance evidence is unavailable.
- The integration PR was created at <https://github.com/rrkroms/agent-skills/pull/1>, passed validation, and merged at `a901be538cbb710bd9fa29756da9ff730f2d5c71`.
- Immutable historical releases are published at:
  - `0.1.0`: <https://github.com/rrkroms/agent-skills/releases/tag/skill/project-docs-manager/v0.1.0>, ZIP SHA-256 `303737a0cba7208df57e32cebe169ca83877a61cf4701b64107aae9b9ea23770`.
  - `0.2.0`: <https://github.com/rrkroms/agent-skills/releases/tag/skill/project-docs-manager/v0.2.0>, ZIP SHA-256 `a52ebfd159b0d7a3e233c4f355dc9d4e03058b7a331184f5495ba1d5006c4292`.
  - `0.3.0`: <https://github.com/rrkroms/agent-skills/releases/tag/skill/project-docs-manager/v0.3.0>, ZIP SHA-256 `f290d9d2d11f69d053a3eb1eeaa17dd1c863c1c1d81ff39653b37d9346ac73d7`.
- Each historical release contains a deterministic component-only ZIP, checksum, and release notes. `isImmutable=true` was verified for all three.
- The separate public governance orphan is published at root commit `016fd9bb43e52a0efa7c08b938bef953ba5395cb` and contains only `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, and `plan/`.
- GitHub branch ruleset `29607984` now requires PRs and the `validate` check on `master`, blocks force pushes/deletion, and allows zero mandatory reviews so the owner can merge reviewed PRs after checks.
- Tag-creation ruleset `29607987` restricts component tag creation to the repository owner; tag-immutability ruleset `29607989` prevents component tag updates/deletion with no bypass actors.
- Immutable GitHub Releases are enabled and verified through the official REST API.
- Version-targeted installation is deferred for a future decision; no installer or installation registry is authorized now.

## 13. Agent feature/bug-to-release approval model

The approved operating model is documented in `docs/AGENT_RELEASE_WORKFLOW.md`.

- The agent implements and tests a requested feature/fix on the owning component's dedicated branch, proposes SemVer from the public contract, updates manifests/changelogs, validates packages, and opens a PR.
- Git mutations require the applicable explicit approval; a feature/bug request alone is not release authorization.
- After PR validation, the agent requests **one combined merge-and-release approval** containing the component, PR, source commit, version bump, tag, checks, package dry-run, and out-of-scope status.
- Approval authorizes only the exact reviewed PR merge, annotated tag creation/push, and CI-built immutable release.
- The agent must never self-approve, bypass PR requirements, use administrator merge privileges, move tags, replace releases, or hide failed/unavailable evidence.
- MAJOR bumps, unclear versions, failed checks, expanded scope, settings changes, history rewriting, existing tags/releases, and post-tag CI failures are mandatory stop-and-ask conditions.
- Every new session must receive `AGENTS.md` and this runbook directly or through DevKit/session setup; their presence in the orphan branch alone does not guarantee automatic discovery.
