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

Not every file uses its type's default skeleton as-is. Three Explanation files, and README, use a variant — see below. When this file and `file-specs.md` disagree on which headings a specific file needs, this file wins.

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
- **Suggested stack (non-binding):** only for the exact files named in `writing-standards.md` section 9. Every other Reference file deletes this heading.
- **Open items:** the `[UNKNOWN: ...]` list, or `none`.
- **See also:** optional list of related files. It never replaces content.

**Explanation skeleton** (the common core; ROADMAP.md and CONTEXT.md use exactly this, with no additions):

```text
# <Title>
> Type: Explanation · Status: Implemented · Verified against: <short git hash or no-git>

## 1. Purpose and scope
## 2. Definitions used in this file
## 3. The explanation
## 4. Open items
```

- **The explanation:** context, then design, then why. Include at least one diagram in text or Mermaid when it helps.
- For ROADMAP.md, "the explanation" is its phases, milestones, and what is out of scope for now.
- For CONTEXT.md, "the explanation" is the digest itself: identity, one diagram, key behaviors, reading order. CONTEXT adds no new facts, so it carries no "Alternatives considered" or "Worked example" — there is nothing of its own to argue for.

**PROJECT_SPEC.md, ARCHITECTURE.md, and DECISIONS.md add two sections** after "The explanation" and before "Open items", because these three genuinely compare choices and benefit from a concrete case:

```text
## 4. Alternatives considered
## 5. Worked example
## 6. Open items
```

- **Alternatives considered:** what else was possible and why it was not chosen. For DECISIONS.md this is the ADR itself: one record per decision, each with its own alternatives.
- **Worked example:** one concrete case followed through the design.
- **ARCHITECTURE.md only:** also add `## Extension points` and `## Suggested stack (non-binding)` before `## Open items`.

**README.md has its own skeleton**, not the generic Explanation one. README is still typed Explanation (it says what the project is and why), but a reader opens it to orient, not to read rationale, and it must read like a normal README:

```text
# <Title>
> Type: Explanation · Status: Implemented · Verified against: <short git hash or no-git>

## Overview
## Features
## Quick start
## Documentation
## Open items
```

- **Overview:** what the project is and why it exists, in a few sentences.
- **Features:** a short bullet list of what it does.
- **Quick start:** at most 5 lines, pointing to GETTING_STARTED.md (or DEVELOPMENT.md when there is no tutorial). Full steps live there, not here.
- **Documentation:** links to 00_DOCS_INDEX.md and any doc a new reader should see first.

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

- Every new managed doc except README.md and AGENTS.md lives in `<docs folder>` (the audit's `docs_folder`). The layout inside that folder is `flat` by default: write `<docs folder>/<FILE>.md` and do not create subfolders.
- `categorized` is opt-in, only when the user asked for topic folders or the docs folder already groups docs that way. Then write `<docs folder>/<category>/<FILE>.md`, using the Category column of `catalog.md`; an extra with no category of its own goes to `extras/`. `00_DOCS_INDEX.md` stays at `<docs folder>/00_DOCS_INDEX.md` in both layouts, and so does `_PLAN.md`.
- Write each file at the Target recorded in its plan row, and create the category folder when it does not exist. Never invent a category that is not in the catalog, and never regroup files by Diátaxis type instead of by Category.
- README.md is written at the repository root. AGENTS.md is written at the root when it is created; an existing one is updated in place.
- Existing files stay where they are and keep their names, even at the repository root. A categorized run therefore mixes old flat paths with new category folders; that is intended, not a violation. Never move an existing file into a category folder to make the tree look tidy.
- Links are relative to the file that contains them: README.md links to the index with its real path (for example `docs/00_DOCS_INDEX.md`), and a file inside the docs folder links back to the root README as `../README.md`. A bare `00_DOCS_INDEX.md` in the root README is a broken link even when the name exists elsewhere.
- In categorized layout the index links include the category folder (`api/API_SPEC.md`), a file inside a category folder links to a sibling category as `../foundation/GLOSSARY.md`, and it links back to the root README as `../../README.md`. Copy markers (`from:`) keep using the bare file name; the check resolves the source by name, so a category folder does not change them.
- The type lives in each file's header line and in the grouping of the index (00_DOCS_INDEX.md).
