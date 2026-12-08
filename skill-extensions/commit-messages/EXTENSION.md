# Commit messages extension

Use this before every commit, including documentation-only, configuration-only and
refactoring commits. It defines the message shape and the evidence a commit must carry.

## When to use

- Before committing any change, in any repository.
- Before presenting a diff for review, so the message is ready when the user approves.
- Never after the fact to justify a commit that already landed; the message is written with
  the change, not manufactured later.

## The message shape

```text
<type>(<scope>): <imperative summary>

Why the change is needed, what behaviour changes, and the trade-offs.
Wrap prose at 72 characters. Use bullets only for enumerable details.

- Optional detail
- Optional detail

Tests: <exact command and result, or "not run (reason)">

Verification: <validators, static checks, manual checks and outcomes>

Notes: <known limitation or follow-up>

Refs: <issue, PR or specification>
```

## Rules

- `type` is one of `feat`, `fix`, `docs`, `refactor`, `perf`, `test`, `build`, `ci`, `chore`,
  `revert`.
- `scope` is optional, lowercase, one word.
- The subject is imperative, has no trailing period, targets 50 characters and must not
  exceed 72.
- The body is required and explains the problem, the change, and why this approach. Do not
  list files or narrate the diff.
- One logical change per commit. If the body needs three unrelated sections, split the
  commit.

## Evidence is mandatory

- `Tests:` is required. Write the exact command and the result. If no test was run, write
  `Tests: not run (reason)`. Never omit the line and never claim a test that was not run.
- `Verification:` is required. List what was actually checked: validators, static checks,
  manual smoke checks, consistency scripts, workspace validators.
- `Notes:` is required when a limitation or follow-up exists.
- `Refs:` is optional; use it for an issue, PR or specification.

## Project conventions win on the subject

A repository may define its own subject format. Follow the repository's format for the
subject; the body and the evidence sections are still mandatory. Record the repository's
subject format in the project profile under conventions, not in this extension.

## Examples

Feature with tests:

```text
feat(uploads): add retry handling for interrupted uploads

Retry a failed chunk three times with exponential backoff before reporting the
upload as failed. This keeps transient network errors from discarding a whole
upload session.

Tests: pwsh -NoProfile -ExecutionPolicy Bypass -File tests\Test-Uploads.ps1 (12 checks passed).

Verification: lint and type checks passed; manual retry test against a throttled endpoint.
```

Configuration-only change:

```text
chore(profile): record the validation command

Add the validation command to the project profile so the agent can run it
without guessing.

Tests: not run (configuration-only change).

Verification: devkit setup and devkit validate passed.
```

## Anti-patterns

- `update`, `fix stuff`, `changes`, `wip` as the summary.
- Past tense in the subject: `added`, `fixed`, `updated`.
- Hiding that tests were not run by omitting the `Tests:` line.
- Narrating the diff instead of explaining why.
- Claiming a test that was not run.
- Writing secret values, credentials, tokens or restricted data into the message.
- Three unrelated changes in one commit.

## Safety

- Never put secret values, credentials, tokens, private paths or restricted data in a
  message.
- Never bypass the host repository's approval rules to commit.
- If the repository uses a Git gateway or approval gate, draft and show the message first,
  then commit only after the user approves.
