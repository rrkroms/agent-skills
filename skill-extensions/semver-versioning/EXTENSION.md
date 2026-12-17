# Semantic versioning extension

Use this extension to assign, review, or document versions for independently released
components. It applies Semantic Versioning 2.0.0 without confusing the official
specification with a repository's local release conventions.

Official specification: <https://semver.org/spec/v2.0.0.html>

## When to use

Use this extension when:

- Assigning a component's first version.
- Selecting a MAJOR, MINOR, or PATCH bump.
- Reviewing a proposed version bump.
- Preparing a component release.
- Checking version, changelog, and Git-tag agreement.
- Documenting a component versioning or release policy.

Do not select a bump from the size of a text diff or from a commit-message label alone.
Do not create a commit, tag, push, or release unless the host repository's approval rules
allow it and the required user approval has been given.

## Authority and scope

Keep these three categories separate:

1. **Official SemVer rules** come from Semantic Versioning 2.0.0.
2. **AI-component adaptation** defines how a documented public contract applies to a
   skill, agent, prompt, or extension. The official specification has no AI-specific
   rules.
3. **Repository conventions** such as `component.json`, component-scoped tags, and ZIP
   packages are local choices, not official SemVer requirements.

A host repository's conventions may be stricter than this extension, but they must not
misrepresent those conventions as official SemVer rules.

## Required inputs

Before choosing a version, identify:

- The component being released.
- Its previous released version and content.
- Its declared public API or public contract.
- Every change included since that release.
- Whether the candidate is a normal release or a prerelease.

SemVer requires software using it to declare a public API. The API may be declared in
code or documentation. If the previous release or public contract is unknown, say so and
ask for the missing information instead of inventing a compatibility decision.

## Official SemVer 2.0.0 essentials

### Normal versions and released content

- Use `MAJOR.MINOR.PATCH`, also written `X.Y.Z`.
- Each part is a non-negative integer without leading zeroes and increases numerically.
- Once a versioned package has been released, its contents must not be modified. Any
  change requires a new version.
- Major version zero (`0.y.z`) is for initial development. Anything may change at any
  time, and the public API should not be considered stable.
- Version `1.0.0` defines the public API used for subsequent compatibility decisions.

The usual FAQ starting point for initial development is `0.1.0`. Rules that assign
specific compatibility promises to `0.x` MINOR or PATCH bumps are additional local
policy, not requirements of the official specification.

### Increments after the major version is greater than zero

| Bump | Required when | Reset |
|---|---|---|
| PATCH (`x.y.Z`) | Only backward-compatible bug fixes are introduced. A bug fix is an internal change that fixes incorrect behavior. | Not applicable. |
| MINOR (`x.Y.z`) | New backward-compatible public functionality is introduced, or public functionality is marked deprecated. | PATCH becomes `0`. |
| MAJOR (`X.y.z`) | Any backward-incompatible public API change is introduced. | MINOR and PATCH become `0`. |

A MINOR release may include patch-level changes. A MAJOR release may include minor- and
patch-level changes. Substantial private functionality or improvements may be released
as MINOR when they do not break the public API.

Examples:

```text
1.4.9 -> 1.4.10   backward-compatible bug fix
1.4.9 -> 1.5.0    backward-compatible functionality or deprecation
1.4.9 -> 2.0.0    backward-incompatible public-contract change
```

### Prereleases

Append a hyphen and dot-separated identifiers after PATCH:

```text
1.0.0-alpha
1.0.0-alpha.1
1.0.0-rc.1
```

Identifiers contain only ASCII alphanumerics and hyphens and must not be empty. Numeric
prerelease identifiers must not contain leading zeroes. A prerelease denotes an unstable
version that might not satisfy the compatibility requirements of the associated normal
release, and it has lower precedence than that normal release.

### Build metadata

Append a plus sign and dot-separated identifiers after PATCH or the prerelease:

```text
1.0.0+build.5
1.0.0-rc.1+exp.sha.5114f85
```

Build metadata identifiers contain only ASCII alphanumerics and hyphens and must not be
empty. Build metadata must be ignored when determining version precedence. Versions that
differ only in build metadata have the same precedence; this does not mean their artifacts
must be identical.

### Precedence

Compare MAJOR, MINOR, and PATCH numerically. For equal core versions, a normal release
outranks its prereleases. Compare prerelease identifiers from left to right: numeric
identifiers compare numerically and have lower precedence than non-numeric identifiers;
non-numeric identifiers compare lexically in ASCII order. More prerelease fields give
higher precedence when all preceding fields are equal. Ignore build metadata.

Official example:

```text
1.0.0-alpha
< 1.0.0-alpha.1
< 1.0.0-alpha.beta
< 1.0.0-beta
< 1.0.0-beta.2
< 1.0.0-beta.11
< 1.0.0-rc.1
< 1.0.0
```

Use the official specification's grammar and section 11 for complete validation and
ordering rules.

## AI-component public contracts

This section is adaptation guidance, not official SemVer text.

For a skill, agent, prompt, or extension, the documented public contract may include:

- Invocation names and commands.
- Required and optional inputs.
- Output formats and artifact schemas.
- Configuration.
- Tool and dependency interfaces.
- Error behavior.
- Explicitly guaranteed workflow behavior.

Identify the contract that consumers actually rely on. Do not invent guarantees that the
component has not declared.

For stable components (`1.0.0` and later), use this local compatibility mapping:

| Change | Classification |
|---|---|
| Correct inaccurate instructions or behavior without breaking or expanding the public contract | PATCH |
| Make a backward-compatible editorial correction to released instructions | PATCH under this repository convention |
| Add an optional backward-compatible workflow, command, or input | MINOR |
| Deprecate supported public functionality | MINOR |
| Rename a required command incompatibly | MAJOR |
| Remove or incompatibly change a required input | MAJOR |
| Make an incompatible output-schema or documented-workflow change | MAJOR |

A large internal rewrite is not automatically MAJOR, and a one-word edit is not
automatically PATCH. Consumer compatibility determines the classification.

Model output is not deterministic merely because the component version is unchanged.
Model, provider, harness, tools, temperature, retrieval data, and evaluation configuration
can change outcomes independently. Record relevant dependencies and evaluation conditions
separately. A version communicates intent; tests and evaluations provide evidence.

## Version-selection procedure

1. Identify the component and previous released version.
2. Read its declared public contract.
3. Compare the release candidate with the previous release, not only with the latest
   commit.
4. Collect every change included in the candidate.
5. Classify each change against the public contract.
6. Select the highest required bump across the complete change set.
7. Apply one bump from the previous release, not one bump per commit.
8. For an initial-development component, use the host repository's declared `0.x` policy
   and do not imply stable compatibility.
9. Record the reason for the bump and the evidence used.
10. Update the component's version metadata and changelog consistently.
11. Run applicable tests and evaluations before claiming readiness.
12. Verify release metadata and package contents before an approved release.

When several changes require different bumps, the highest one wins:

```text
PATCH + MINOR           -> MINOR
PATCH + MINOR + MAJOR   -> MAJOR
```

Version independently consumable components independently. Do not bump unrelated
components. Use a fixed release group only when the repository explicitly defines one and
its members genuinely must be released together.

## Optional repository release conventions

This section applies only when the host repository adopts these conventions.

### Version metadata

Each component owns a `component.json` and `CHANGELOG.md`. The manifest is the version
source of truth:

```json
{
  "schema": 1,
  "id": "example-component",
  "type": "extension",
  "version": "0.1.0",
  "entrypoint": "EXTENSION.md"
}
```

Do not put a `v` prefix in the manifest version. The `v` belongs to the Git-tag format.

### Component-scoped tags

```text
skill/<id>/v<version>
agent/<id>/v<version>
extension/<id>/v<version>
```

Prompt components are metadata-only and are never tagged or packaged.

A tag points to a repository commit; its scoped name identifies the component release.
The tag's type, ID, and version must match the component metadata. Never move, reuse, or
delete a published tag. Publish a correction under a new version.

### Release packages and consumers

- Build `<id>-<version>.zip` from only the component directory.
- Give the archive one top-level `<id>/` directory.
- Inspect the file list to exclude unrelated components and secret-bearing files.
- Attach checksums and the component changelog to the component-scoped release.
- Record an immutable source revision in consumers even when they also record a semantic
  version. SemVer communicates compatibility intent; an immutable commit pin provides
  reproducible source selection.

## Review report

When asked to recommend or review a bump, provide this evidence compactly:

```text
Component: <id>
Previous version: <version or initial release>
Proposed version: <version>
Public contract: <documented contract used>
Included changes: <changes since the previous release>
Bump reason: <highest-impact compatibility decision>
Metadata: <manifest, changelog, and tag agreement or not checked>
Verification: <actual tests/evaluations and results, or not run with reason>
```

## Anti-patterns

- Guessing a bump without knowing the previous release and public contract.
- Treating every prompt rewrite as MAJOR or every wording edit as PATCH.
- Deriving a release decision only from commit labels or diff size.
- Applying one version bump per commit instead of per release.
- Bumping unrelated components.
- Replacing a released artifact under the same version.
- Moving or reusing a published tag.
- Treating build metadata as a compatibility or dependency constraint.
- Assuming a higher version proves better quality or compatibility.
- Claiming tests or evaluations ran when they did not.

## Safety

- Never bypass the host repository's approval requirements.
- Do not create commits, merges, tags, pushes, or releases without explicit approval.
- Do not use a fast-forward for a component integration merge when the repository requires
  a visible two-parent `--no-ff` merge.
- Never include secrets, credentials, private keys, or restricted data in changelogs,
  release notes, tags, or packages.
- If required evidence is unavailable, report the limitation rather than guessing.

## Official references

- Semantic Versioning 2.0.0: <https://semver.org/spec/v2.0.0.html>
- Official specification source: <https://github.com/semver/semver/blob/master/semver.md>
- Official specification repository: <https://github.com/semver/semver>
