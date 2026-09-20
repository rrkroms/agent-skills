# Diátaxis: the four types

Contents: 1 Why · 2 The four types · 3 Purity tests · 4 Skeletons · 5 Header line · 6 Layout

## 1. Why

Diátaxis sorts docs by what the reader needs at that moment: to learn, to get a task done, to look something up, or to understand. These are four different readers. One doc that tries to serve all four serves none, and a coding model that reads it cannot tell a rule from an example or a reason. So every file gets exactly one type, and the type decides how the file is written.

## 2. The four types

| Type | The reader's need | Write it as | Never put in it |
|---|---|---|---|
| Tutorial | "Teach me by doing" | One guaranteed path. Numbered steps. Show the expected output after each step. | Options, theory, alternatives |
| How-to | "Help me do X" | Title = the goal. Prerequisites, numbered steps, a verify step, troubleshooting. | Why-explanations, complete field tables |
| Reference | "Tell me exactly what X is" | Neutral, complete, consistent tables. Exact names, types, values. | Opinions, step-by-step guides for the reader |
| Explanation | "Help me understand why" | Prose, diagrams, trade-offs, alternatives considered. | Step-by-step instructions, exhaustive field lists |

"Self-contained" (a setting of this skill) does not mean a file contains all four types. It means the file defines every term it uses.

## 3. Purity tests

Ask four questions about a file:

1. Does it teach a beginner from zero by doing? Then it is a Tutorial.
2. Does it help someone who knows the basics finish a specific task? Then it is a How-to.
3. Does it describe what exists, neutrally and completely? Then it is Reference.
4. Does it explain why things are the way they are? Then it is Explanation.

If more than one answer is yes, the file is mixed. Split it, or move the misplaced section to the file of the right type.

The deciding question is who is addressed. Reference describes the system ("the scheduler rejects a task when the queue is full"), so a numbered list of what the system does, in order, is fine in Reference. How-to and Tutorial address the reader ("run", "open", "check"). Explanation discusses and compares.

Red flags:

- Reference: instructions to the reader ("Step 1: install ..."), opinions, or "because the design chose".
- Tutorial: option lists, spec tables, or design rationale. State a needed fact in one sentence instead.
- How-to: design rationale, or a complete field table (link is not allowed; state the one fact needed).
- Explanation: numbered instructions to the reader.

## 4. Skeletons

Use these exact heading names. The check script looks for them. Numbers in headings are optional. Copy a skeleton and fill it in; do not add guidance text to the headings.

**Reference skeleton** (all Reference files):

```text
# <Title>
> Type: Reference · Status: Implemented · Verified against: <short git hash or no-git>

## 1. Purpose and scope
## 2. Definitions used in this file
## 3. Specification
## 4. Algorithms
## 5. Examples
## 6. Forbidden
## 7. Extension points
## 8. Suggested stack (non-binding)
## 9. Open items
## See also
```

What goes in each section:

- **Purpose and scope:** what the file covers, what it does not, and who reads it.
- **Definitions used in this file:** every term, enum, type, and state used below. Tables owned by another file appear here as copy blocks.
- **Specification:** the tables that apply. Fields: `Field | Type | Required | Default | Constraints | Description | Example`. States: `State | Meaning | Terminal?`. Transitions: `From | Event | Guard | To | Side effects`. Errors: `Code | Trigger | Retryable | Caller action | System action`. Write `n/a` for a table that does not apply.
- **Algorithms:** pseudocode for each required algorithm (`writing-standards.md` section 5), or `n/a`.
- **Examples:** at least one complete example with realistic values.
- **Forbidden:** constraints stated as facts (`writing-standards.md` section 4), or `n/a`.
- **Extension points:** items (a) to (e) of `writing-standards.md` section 8, or `Extension points: none`.
- **Suggested stack (non-binding):** only where a technology choice matters (storage, queue, browser runtime, streaming transport, API framework, dashboard). Otherwise delete this heading.
- **Open items:** the `[UNKNOWN: ...]` list, or `none`.
- **See also:** optional list of related files. It never replaces content.

**Explanation skeleton** (PROJECT_SPEC, ARCHITECTURE, DECISIONS, ROADMAP, CONTEXT, README):

```text
# <Title>
> Type: Explanation · Status: Implemented · Verified against: <short git hash or no-git>

## 1. Purpose and scope
## 2. Definitions used in this file
## 3. The explanation
## 4. Alternatives considered
## 5. Worked example
## 6. Open items
```

- **The explanation:** context, then design, then why. Include at least one diagram in text or Mermaid.
- **Alternatives considered:** what else was possible and why it was not chosen.
- **Worked example:** one concrete case followed through the design.
- ARCHITECTURE.md only: add `## Extension points` and `## Suggested stack (non-binding)` before `## Open items`.

**How-to skeleton** (TESTING, IMPLEMENTATION_GUIDE, ARCHITECTURE_CHECKLIST, DEVELOPMENT, AGENTS, DEPLOYMENT, HOWTO_ADD_*):

```text
# How to <goal>
> Type: How-to · Status: Implemented · Verified against: <short git hash or no-git>

## Goal and when to use this
## Prerequisites
## Steps
## Verify it worked
## Troubleshooting
```

- **Title:** the goal, for example "How to run the tests". For AGENTS.md use "How to work on <project> as an AI agent".
- **Prerequisites:** exact versions found in the repo, tools, and access.
- **Steps:** numbered; each step is one action, the exact command, and the expected result.
- **Troubleshooting:** symptom, cause, fix.

**Tutorial skeleton** (GETTING_STARTED):

```text
# <Title>
> Type: Tutorial · Status: Implemented · Verified against: <short git hash or no-git>

## What you will see
## Before you start
## Steps
## What you achieved
```

- **What you will see:** one or two sentences about the end result.
- **Steps:** numbered; the command, then the expected output right after it; at most one sentence of explanation per step.
- **What you achieved:** what works now and where to go next (name the How-to and Reference files).

## 5. Header line

Every file has this line directly under the title:

```text
> Type: <Tutorial | How-to | Reference | Explanation> · Status: <Implemented | Partial | Planned> · Verified against: <short git hash or no-git>
```

- **Type** is the type from the catalog (or the extra's type from the plan).
- **Status:** Implemented = everything in the file exists in the project. Partial = some of it does. Planned = the project does not have it yet.
- **Verified against:** the short commit hash if you can read git, otherwise `no-git`.

## 6. Layout

- Keep the layout flat: README.md and AGENTS.md at the repository root; all other docs in the existing docs folder, or in `docs/` if there is none. Do not create a folder per type unless the repository already does.
- Existing files stay where they are and keep their names.
- The type lives in each file's header line and in the grouping of the index (00_DOCS_INDEX.md).
