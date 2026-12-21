# Agent Feature/Bug-to-Release Workflow

- **Status:** approved operating model.
- **Purpose:** let an agent implement a feature or fix and carry it through validation, PR, tag, and release without self-approving a release.
- **Installation mechanism:** unchanged and deferred for a future decision.
- **Prompt components:** metadata-only. Never create prompt-scoped tags, prompt packages, or prompt GitHub Releases.

## 1. Required session instructions

Before acting, the agent must read and follow:

1. `AGENTS.md`
2. This runbook
3. `docs/RELEASING.md` when it reaches versioning or release work
4. The target component's public contract and tests

If these files are not present in the session's worktree, the user or DevKit must supply them. Do not rely on conversation memory. The current references are available through:

```powershell
git show origin/governance:AGENTS.md
git show origin/governance:docs/AGENT_RELEASE_WORKFLOW.md
```

## 2. Responsibilities

### Agent

- Identify the owning component and use its dedicated branch.
- Implement only the requested feature or bug fix.
- Add or update tests and acceptance evidence.
- Propose a SemVer bump from the component's documented public contract.
- Update `component.json`, any `VERSION` file, and `CHANGELOG.md` consistently.
- Generate integration metadata only in an integrated tree.
- Run applicable validation and package dry-runs.
- Request the required approvals and report exact evidence.
- After approval, merge the validated PR, create and push the approved tag, and monitor release CI.
- Report the published GitHub Release URL and verification results.

### Human approver

Approve, reject, or narrow the proposed release. Approval covers only the exact reviewed:

- Component and change scope
- Source commit and PR
- Version bump
- Component-scoped tag
- PR merge and tag push
- CI-built GitHub Release

The agent must never approve its own release.

### GitHub Actions and packager

- `validate.yml` validates metadata, catalogs, generated files, and tests.
- `release.yml` requires an annotated component tag and a clean tagged checkout, runs validation, and calls `release_component.py`.
- `release_component.py` builds the component-only ZIP, checksum, and version notes.
- GitHub CLI creates a draft release, uploads assets, and publishes it. Immutable releases prevent later modification.

## 3. Standard workflow

### Step 1 — Understand scope

1. Read the user's feature/bug request.
2. Identify the component and its dedicated branch. Do not put its data on another component's branch or directly on `master`.
3. Read the component's public contract, current version, previous release, and test commands.
4. If the requested scope or owning component is unclear, stop and ask.

### Step 2 — Implement

1. Make only the requested change on the dedicated branch.
2. Add or update tests for the changed behavior.
3. Run the component's tests and applicable acceptance checks.
4. Keep unrelated files and components unchanged.

### Step 3 — Select a version

1. Compare the candidate with the previous release, not only the latest commit.
2. Use Semantic Versioning 2.0.0 and `skill-extensions/semver-versioning/EXTENSION.md`.
3. If the user specified PATCH, MINOR, or MAJOR, check the evidence against that request rather than blindly following it.
4. If the public contract or correct bump is unclear, stop and ask.
5. MAJOR always requires a separate explicit version-policy approval.
6. Update `component.json`, any `VERSION` file, and `CHANGELOG.md` consistently. Never modify an already published version's contents.
7. For `prompts/project-docs-manager/`, generate `PROMPT.md` from the same skill commit and mirror the main skill's version and history exactly. The `project-docs-manager-prompt` ID exists only to avoid a collision; never assign it an independent version.

### Step 4 — Verify implementation

Run every applicable check, including:

```powershell
python scripts/validate_components.py
python -m unittest discover -s scripts -p "test_*.py"
```

Run each affected component's tests from its own directory. For `project-docs-manager`, also run:

```powershell
python scripts/acceptance.py --component-dir . --json <outside-report-path>
```

Validate generated artifacts and perform a local package dry-run where applicable. After changing `skills/project-docs-manager/SKILL.md` or `skills/project-docs-manager/references/`, regenerate the prompt edition with `python prompts/project-docs-manager/scripts/build_all_in_one.py` and follow `prompts/project-docs-manager/README.md`. Keep regression tests scoped to the component's public contract; do not add builder-specific or title-specific tests that do not enforce it. Never hide a failure or describe unavailable evidence as passing.

### Step 5 — Request implementation approval

Before commits, pushes, or PR creation, present:

```text
Implementation approval requested

Component: <id>
Branch: <dedicated branch>
Change: <feature/fix summary>
Version: <current> -> <proposed>
Changed paths: <paths>
Tests: <exact commands and results>
Package dry-run: <result or not run with reason>
Open questions: <none or list>
```

Proceed only after the required approval. If the user has already explicitly approved those exact Git operations for this task, record that approval rather than requesting it again.

### Step 6 — Commit, push, and open PR

1. Stage only the component-owned files.
2. Commit with the actual test and verification evidence.
3. Push the dedicated branch.
4. Open a pull request to `master`.
5. Wait for the required `validate` check and inspect its annotations and result.

Direct pushes to `master` are prohibited. Do not bypass branch rules or use administrator merge privileges.

### Step 7 — Request combined merge-and-release approval

After PR validation passes, present exactly one combined release approval request:

```text
Merge and release approval requested

Component: <id>
Change: <feature/fix summary>
PR: <URL and number>
Source commit: <full SHA>
Version: <current> -> <proposed>
Tag: <type>/<id>/v<version>
Checks: <exact passing results>
Package dry-run: <result>
Out-of-scope changes: <none or list>

Reply "Approve merge and release" to authorize:
1. Merging this PR with a merge commit.
2. Creating and pushing the approved annotated tag.
3. Publishing the CI-built immutable GitHub Release.
```

Do not merge or tag before this approval. A request for a feature/fix and version update alone does not authorize these irreversible steps.

### Step 8 — Merge and tag after approval

Use `<id> v<version>` for GitHub Release titles rather than the full scoped tag. For example, `project-docs-manager v0.3.1`.

1. Merge the validated PR with a merge commit and verify its parents.
2. Verify post-merge validation on `master`.
3. Create the approved annotated tag at the exact approved commit.
4. Verify the tag object type and dereferenced commit.
5. Push only that tag. Never move or reuse a published tag.

If GitHub says the PR is behind, do not merge `master` into the dedicated component branch. Create an integration branch from current `master`, merge the dedicated branch into that integration branch, validate it, and update the PR through that integration path.

### Step 9 — Verify release publication

`release.yml` must complete all of these:

- Annotated tag and clean tagged checkout verified
- Metadata/catalog validation passed
- Tests passed
- Component-only archive built and inspected
- SHA-256 generated
- Draft release created
- Archive and checksum uploaded
- Release published

The agent then verifies and reports:

- Release URL
- Tag and source commit
- `isDraft=false`
- `isImmutable=true`
- ZIP and checksum asset names
- Published ZIP SHA-256

If any step fails, stop and report the failure. Do not move the tag, create a replacement release, or invent a new version without explicit approval.

## 4. Mandatory stop conditions

Stop and ask the user before proceeding when any of these occurs:

- A test, acceptance check, annotation, or required validation fails
- Required evidence is unavailable
- Version classification is unclear or MAJOR is proposed
- The task expands beyond the original feature/bug scope
- Another component, shared workflow, ruleset, credential, or repository setting needs modification
- Reset, rebase, force-push, deletion, or history rewriting is requested
- A tag or release already exists, or release CI fails after tag creation
- Secrets or restricted files may be included
- Installation behavior needs a new mechanism or responsibility assignment
- The agent lacks the instructions or permissions required for the next step

Never bypass these gates with `--admin`, force-push, tag mutation, release replacement, or self-approval.

## 5. Current release boundary

The historical `0.1.0`, `0.2.0`, and `0.3.0` releases were reviewed, packaged, and uploaded manually. Future releases must use the tag-triggered `release.yml` workflow. No automatic release is produced merely by editing a version file; an approved component tag or reviewed manual dispatch is required.
