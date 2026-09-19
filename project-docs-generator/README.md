# project-docs-generator

Universal skill for generating comprehensive project documentation using the **Diátaxis framework** (Tutorials + How-to Guides + Reference + Explanation).

Works for **any project type** — with or without source code, with or without existing docs.

---

## What It Does

Analyzes a project and generates **38 markdown files** covering:

- Foundation (index, glossary, identity model)
- Core specs (architecture, state machines, data contracts)
- API layer (spec, model registry, compatibility)
- Lifecycle management (accounts, sessions, tasks, requests)
- Workflow (tool calling, streaming)
- Infrastructure (resources, database, errors)
- Operations (security, privacy, observability)
- Implementation (testing, roadmap, checklists)
- Introduction (README, dev guide, agent rules)

Every file follows Diátaxis quadrant purity — no mixing tutorials with references, no mixing explanations with how-tos.

---

## Installation

### Claude Code

```bash
# Copy to your skills directory
cp -r .claude/skills/project-docs-generator ~/.claude/skills/

# Or use the plugin system
/plugin marketplace add anthropics/skills
```

### OpenCode

```bash
# Copy to OpenCode skills directory
cp -r .claude/skills/project-docs-generator .opencode/skills/
```

### Any Agent

Copy the `SKILL.md` file to your agent's skills directory, or paste its contents into your system prompt.

---

## Usage

### Basic

```
"Document this project"
"Generate documentation for this repo"
"Create project specs"
```

### With Preset

```
"Document this project using api-only preset"
"Generate core-only documentation"
"Create lifecycle documentation"
```

### With Custom File List

```
"Document this project, only generate API_SPEC.md, ARCHITECTURE.md, and README.md"
```

---

## Presets

| Preset | Files Generated | Use When |
|--------|----------------|----------|
| `full` | All 38 files | Default — complete documentation |
| `api-only` | 9 files | Only need API layer docs |
| `core-only` | 11 files | Only need foundation + architecture |
| `lifecycle` | 10 files | Only need state/lifecycle docs |
| `custom` | User-specified | Pick exactly what you need |

---

## How It Works

1. **Project Analysis** — reads repo structure, config files, source code, existing docs
2. **Inference** — determines project type, architecture, entities, tech stack
3. **File Adaptation** — renames template files to match project domain
4. **Generation** — produces files in dependency order (batches for parallelism)
5. **Consistency Scan** — verifies terminology, cross-references, no contradictions
6. **Reporting** — summary of what was generated and any issues found

---

## Required Skills (Optional)

This skill works standalone, but these optional skills improve results:

| Skill | Source | Install |
|-------|--------|---------|
| `documentation-writer` | anthropics/skills | `npx skills add anthropics/skills/documentation-writer` |
| `find-skills` | vercel-labs/skills | `npx skills add vercel-labs/skills/find-skills` |

---

## Skill Hubs

- [skills.sh](https://skills.sh) — Agent Skills Directory
- [anthropics/skills](https://github.com/anthropics/skills) — Anthropic official skills (177K+ stars)
- [vercel-labs/skills](https://github.com/vercel-labs/skills) — Vercel skills collection

---

## File Structure

```
.claude/skills/project-docs-generator/
├── SKILL.md      # The master prompt (636 lines)
└── README.md     # This file
```

---

## Compatibility

Works with:
- Claude Code
- OpenCode
- Cursor
- Windsurf
- Any agent that supports SKILL.md format
