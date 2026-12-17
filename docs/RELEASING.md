# Component versioning and releasing

This guide defines the repository's component metadata, validation, packaging, and release procedure. It does not replace the public contract of an individual component.

## 1. Release units and metadata

Each independently consumable skill, agent, prompt, or extension owns a directory containing:

```text
component.json
CHANGELOG.md
<declared entrypoint>
```

Example:

```json
{
  "schema": 1,
  "id": "semver-versioning",
  "type": "extension",
  "version": "0.1.0",
  "entrypoint": "EXTENSION.md"
}
```

`component.json` is the version source of truth. A legacy `VERSION` file, when present, must contain the same version. IDs are lowercase, hyphenated, stable, and unique. Entrypoints must be relative files contained within the component directory.

Root `catalog.json` is generated from component manifests and `legacy-components.json`. Do not edit it manually. After an approved metadata change, regenerate and validate it:

```powershell
python scripts/validate_components.py --write-catalog
python scripts/validate_components.py
```

`legacy-components.json` explicitly records pre-existing assets whose versions cannot be established from repository evidence. Legacy entries produce visible warnings. They cannot be packaged or released until migrated; this prevents an invented version from entering the release system.

To migrate a legacy asset:

1. Identify its public contract and previous release evidence.
2. Choose an initial or successor version through the reviewed SemVer procedure. Do not guess.
3. Add its `component.json` and `CHANGELOG.md`.
4. Remove its legacy record.
5. Regenerate `catalog.json` and run all validation.
6. Review and commit the migration separately from unrelated changes.

## 2. Select a semantic version

Use [Semantic Versioning 2.0.0](https://semver.org/spec/v2.0.0.html) and the repository's `skill-extensions/semver-versioning/EXTENSION.md` extension.

1. Identify the component and its previous released version.
2. Read its declared public contract.
3. Compare the candidate with the previous release, not only the latest commit.
4. Collect all included changes and select the highest required bump.
5. Apply one bump per component per release:
   - PATCH for backward-compatible bug fixes.
   - MINOR for backward-compatible functionality and deprecations.
   - MAJOR for incompatible public-contract changes.
6. Keep `0.x` components explicitly in initial development; do not imply stable compatibility.
7. Update `component.json`, any `VERSION` file, and the component changelog consistently.

Do not bump unrelated components. Do not classify a prompt change from diff size alone. Model and harness versions are separate compatibility evidence, not substitutes for component versions.

## 3. Validate before release

Run from the repository root:

```powershell
python scripts/validate_components.py
python -m unittest discover -s scripts -p "test_*.py"

Push-Location skills/project-docs-manager
python -m unittest discover -s scripts -p "test_*.py"
Pop-Location

Push-Location skills/project-aware-model-recommender
python -m unittest discover -s tests -p "test_*.py"
Pop-Location
```

Also run component-specific checks affected by the change. Regenerate generated files through their existing build scripts. Do not release while a required check is failing or was not run.

The validator checks manifests, matching changelogs, IDs, SemVer syntax, entrypoints, optional `VERSION` agreement, legacy records, conventional unregistered assets, consumer extension catalogs and installed locks, payload hashes, and generated-catalog consistency. It prints legacy assets explicitly rather than silently ignoring them.

## 4. Verify a component tag

Tag convention:

```text
skill/<id>/v<version>
agent/<id>/v<version>
extension/<id>/v<version>

Prompt components are metadata-only. They are never tagged, packaged, or published as GitHub Releases.
```

The semantic version in `component.json` does not include `v`. The tag must match the manifest type, ID, and version exactly.

Check a proposed tag without creating it:

```powershell
python scripts/release_component.py verify-tag --tag extension/semver-versioning/v0.1.0
```

Published tags and artifacts are immutable. Never move or reuse a tag. Publish a correction as a new version.

## 5. Build and inspect a package

Build locally without creating a Git tag or GitHub Release:

```powershell
python scripts/release_component.py package --component semver-versioning --output-dir dist
```

Or resolve the component from its tag:

```powershell
python scripts/release_component.py package --tag extension/semver-versioning/v0.1.0 --output-dir dist
```

The packager:

- Resolves the component only from reviewed `catalog.json` metadata.
- Revalidates the manifest and changelog.
- Includes only the selected component directory.
- Produces `<id>-<version>.zip` with one top-level `<id>/` directory.
- Uses sorted files and fixed ZIP timestamps for deterministic archives.
- Writes `<id>-<version>.sha256` and `release-notes.md`.
- Rejects symlinks, path traversal, cache files, credential directories, `.env` files, and private-key suffixes.

Inspect all three outputs before publishing. A package command is a local build, not approval to tag or release.

## 6. Publish through GitHub Actions

After validation, review, and explicit release approval:

1. Ensure the intended component commit is integrated and pushed.
2. Create an annotated component-scoped tag at the approved commit.
3. Push that exact tag; do not push a moving branch as a release reference.
4. `.github/workflows/release.yml` validates the tagged checkout, builds the component archive, creates a draft GitHub Release, attaches the archive and checksum with the version changelog notes, and only then publishes it.

Example commands, only after explicit tag and release approval:

```powershell
git tag -a extension/semver-versioning/v0.1.0 <approved-commit> -m "Release semver-versioning 0.1.0"
git push origin extension/semver-versioning/v0.1.0
```

The release workflow requires an annotated Git tag, confirms that its dereferenced commit equals the clean tagged checkout, and fails if the tag and metadata disagree, the package is invalid, or the GitHub Release already exists. A manual `workflow_dispatch` requires an explicit existing tag name and checks out that tag before packaging.

GitHub Release titles use `<id> v<version>` (for example, `project-docs-manager v0.3.1`), not the full component-scoped tag.

## 7. Required GitHub enforcement

Repository settings are external to Git and must be changed only with explicit administrative approval.

Configure and verify these controls before calling enforcement complete:

- Protect `master` against deletion and force pushes.
- Require the `validate` status check from `.github/workflows/validate.yml` before merging into `master`.
- Restrict component-tag creation to authorized maintainers or the release process.
- Prevent component-tag updates and deletion for `skill/**`, `agent/**`, and `extension/**`. Prompt components have no release tags and therefore need no tag rulesets.
- Enable GitHub release immutability; the workflow creates a draft, uploads all assets, and only then publishes the release.
- Keep workflow permissions at the minimum required: read for validation and contents-write only for publishing releases.
- Require a human-approved release tag or reviewed manual dispatch; never allow a model to self-approve a release.

Local hooks are optional convenience and are not a substitute for required server-side checks.

## 8. Component integration merges

Use `--no-ff` for component integration merges so the graph retains the visible two-parent link. When integrating a component-only branch into `master`, take only the intended component path and preserve every other path.

Before pushing, verify:

- The merge commit has the expected two parents.
- The graph shows the component branch link.
- Only intended component paths changed from the previous `master`.
- The integrated component tree matches the approved component branch.
- All applicable tests pass on the integrated tree.

Small component changes can be committed directly on their component branch; an additional feature branch is not automatically required.

## 9. Installation scope

A version-targeted installation mechanism is intentionally deferred for a future decision. This repository currently produces tags, component archives, checksums, and release notes only. Do not add an installer or assign installation responsibility to another tool without an explicit user decision.
