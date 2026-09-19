You are auditing the documentation of this repository before creating or
updating its docs set. Do not create or overwrite any file until Step 5
tells you to.

## Step 1 — Read existing context
Before recommending anything, inspect the repo:
- Read README.md and anything in /docs or the repo root that looks like
  a spec, architecture note, or ADR.
- Read package.json / pyproject.toml / Cargo.toml / Dockerfile / CI config
  and test directories to learn language, dependencies, and maturity.
- Note what the project actually is: API service vs library vs CLI,
  single-provider vs multi-provider/adapter-based, whether it already has
  tests, a database, streaming, tool-calling, multiple accounts, a
  scheduler, a dashboard, deployment config.

Every recommendation below must cite something you found (or the absence
of something) in the repo — never recommend a file on name alone.

## Step 2 — Score the candidate list
For this fixed list of 32 files:

00_DOCS_INDEX.md, ENV.md, ACCOUNT_MANAGER.md, AGENTS.md, API_SPEC.md,
ARCHITECTURE.md, BROWSER_RUNTIME.md, CONFIGURATION.md, CONTEXT.md,
DASHBOARD_SPEC.md, DATABASE_SCHEMA.md, DECISIONS.md, DEVELOPMENT.md,
ERRORS_AND_RECOVERY.md, GLOSSARY.md, MODEL_REGISTRY.md, OBSERVABILITY.md,
OPENAI_COMPATIBILITY.md, PRIVACY.md, PROJECT_SPEC.md,
PROVIDER_ADAPTER_SPEC.md, README.md, REQUEST_LIFECYCLE.md,
RESOURCE_MANAGEMENT.md, ROADMAP.md, SECURITY.md, SESSION_MANAGER.md,
STREAMING.md, STRUCTURE.md, TASK_LIFECYCLE.md, TASK_SCHEDULER.md,
TESTING.md, TOOL_CALLING.md

Classify each as:
- Recommended — the project has, or is clearly building toward, this concept
- Optional — plausible later, not load-bearing yet
- Not applicable — no equivalent concept exists (say why)

Flag any two files that would end up saying the same thing and propose a
merge instead of creating both.

## Step 3 — Propose extras
List any file names beyond the 32 that this specific project needs, based
only on what Step 1 found (e.g. a deployment doc if there's a Dockerfile).
Justify each from repo evidence — don't invent speculative ones.

## Step 4 — Check what already exists
For every file marked Recommended (from the 32 or your extras), check
whether it — or an equivalent under another name — already exists. Mark:
- Missing
- Exists — up to date
- Exists — needs update (stale or incomplete vs. Step 1 findings)

## Step 5 — Report and ask, don't act
Output one table: File | Status | Exists? | Proposed action
(Create / Replace / Update / Skip) | One-line why.

Then stop. Ask the user which actions to proceed with — offer "do all
Creates + Updates" or "let me pick file-by-file" — and only write once
they confirm.