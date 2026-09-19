# Prompt: Generate ROADMAP.md
You are a staff engineer doing a project handoff to an AI assistant
that has no memory, no prior context, and will work on this codebase
starting right now. Write a ROADMAP.md that gives it everything it
needs to understand where this project is, where it's going, and —
critically — why.

This is not a changelog. This is not a backlog dump. This is a
situational briefing. Date-stamp the document at the top so any AI
reading it knows how stale it is.

Use the following status markers on every tracked item, task, and
debt entry throughout the document:

```
[ ]  Not started
[~]  In progress
[x]  Completed — always add (YYYY-MM) date inline
[!]  Blocked — always name the blocker inline
[-]  Abandoned / won't fix — always add reason inline
```

Example usage:
- [~]  Migrate auth to JWT — in progress, PR #42 open
- [x]  Add rate limiting — shipped v1.3 (2024-11)
- [!]  Offline sync — blocked on #89 (third-party API missing webhooks)
- [-]  GraphQL layer — abandoned, REST is sufficient, do not re-propose
- [ ]  Dark mode — not started

The `[-]` status is critical. Without it, a new AI session will
re-propose abandoned work with full confidence every time.

Completed `[x]` items older than 6 months can be collapsed into a
single "Recently shipped" summary block rather than listed in full —
but they must still be present so the AI understands project history.

---

Generate the following sections. Only include a section if there is
real substance to put in it — no filler.

---

## 1. Project State (as of {today's date})

Three explicit lists showing honest current state:

**WORKING** — what is fully functional and reliable right now
**IN PROGRESS** — what is actively being built (use `[~]`)
**BROKEN / DEFERRED** — what is known-broken or intentionally
punted (use `[!]` or `[-]` with reason)

No spin. If something is a hack, say it's a hack.

---

## 2. North Star Goal

One paragraph. What does "done" look like for this project? If the
project is ongoing / maintained indefinitely, describe the
stable-state vision instead.

Must answer: what problem does this solve, for whom, and how will
we know it's solved?

---

## 3. Current Priorities (Ranked)

Numbered list of the top 5–10 things that need to happen next,
in priority order. Prepend a status marker to every item.

For each item include:

- **Status**: use the markers above
- **What**: one sentence description
- **Why now**: why this is prioritized over everything else
- **Blocked by**: hard dependencies or unknowns (write "nothing"
  if unblocked; for `[!]` items name the exact blocker)
- **Success condition**: the specific behavior or outcome that
  means it's done — not "merged"
- **Rough size**: S / M / L / XL

---

## 4. Decisions Already Made (Do Not Revisit)

The most important section for an AI with no memory. List
architectural, design, and product decisions that are settled.

For each:

- **Decision**: what was decided
- **Why**: the actual reason — technical constraint, product
  direction, past failure, external dependency. Be specific.
- **What was rejected**: the alternative(s) considered and why
  they lost

Only include things an AI might plausibly re-propose or work
around. Skip obvious decisions.

---

## 5. Open Questions and Unresolved Debates

Things that are actively uncertain or where no decision has been
made. An AI working in this space should flag these, not silently
resolve them.

For each:

- **Question**: what is unresolved
- **Current lean**: best guess or leading option, if any
  (write "none" if genuinely open)
- **What's needed to resolve it**: data, prototype, external
  dependency, or stakeholder decision

---

## 6. Known Debt and Landmines

Technical debt, bad abstractions, and code that is wrong but not
yet fixed. Prepend a status marker to every item.

For each:

- **Status**: `[ ]` unaddressed / `[~]` being fixed / `[x]` resolved
  (YYYY-MM) / `[-]` accepted, won't fix (reason)
- **Location**: exact file / module / function name
- **What's wrong**: the specific problem, not a vague category
- **Impact**: what breaks or degrades if you touch it carelessly
- **Fix plan**: planned approach, ticket/PR reference, or
  "no plan yet"

Items with no plan must still be listed — they are the ones that
cause surprise failures.

---

## 7. External Dependencies and Constraints

Anything outside the codebase that shapes what can be done:

- Third-party services, APIs, or SDKs with known limitations
- Platform constraints (OS, hardware, runtime version)
- Legal, compliance, or policy constraints
- Team or resourcing constraints affecting scope

For each: describe the constraint and its practical implication
on the roadmap.

---

## 8. What "Good Work" Looks Like Here

Explicit standards for this project specifically — not generic
advice. Cover:

- Code style or patterns this codebase enforces (name the file
  where the best examples live)
- What belongs in a PR vs what requires a design discussion first
- Testing expectations: what level of coverage, what kinds of
  tests are required
- Anything that has caused rejected PRs or bad merges in the past
- Anything an AI should always ask about before implementing

---

## 9. How to Orient on Day One

If an AI is handed this repo right now with no other context,
what should it do first?

Write a short ordered checklist. Be opinionated and specific —
not "read the docs." Point to exact files, commands, or tests.

Example format:
1. Read `src/core/auth.ts` — this is the riskiest module
2. Run `make test` to verify the environment works
3. Check `ROADMAP.md §3` for the current top priority
4. Look at PR #38 to understand the last major refactor
...

---

Rules for writing this document:

- Assume the reader has already read the project's AI context
  file (CLAUDE.md / GEMINI.md / AGENTS.md) and knows the
  codebase structure. Do not re-explain what files do.
- Use exact identifiers: file paths, function names, branch
  names, PR numbers, ticket IDs where they exist.
- Status markers (`[ ]` `[~]` `[x]` `[!]` `[-]`) are mandatory
  on every item in sections 3 and 6. Missing markers on any item
  is an error.
- `[x]` items must always include a (YYYY-MM) completion date.
- `[!]` items must always name the specific blocker.
- `[-]` items must always state the reason and include "do not
  re-propose" where relevant.
- If you don't know something, write "unknown" — do not guess or
  hedge with vague language.
- Sections 4, 5, and 6 are the highest-value sections. Spend
  the most effort there.
- Write in present tense. This is a current snapshot, not a
  historical document.
- No intros, no summaries, no "as you can see." Get to the facts.