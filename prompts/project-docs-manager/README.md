# Project Docs Manager prompt edition

This component contains the generated prompt-only edition of `project-docs-manager` and the utility used to regenerate it. The main skill remains in `project-docs-manager/`.

## Files

```text
prompts/project-docs-manager/
├── PROMPT.md                  generated prompt-only edition; do not edit
├── README.md                  this build and usage guide
├── component.json             component identity and linked version
├── CHANGELOG.md               history mirroring the main skill
└── scripts/
    └── build_all_in_one.py    deterministic prompt builder
```

`PROMPT.md` is generated from `project-docs-manager/SKILL.md` and `project-docs-manager/references/`. It is not an independently authored prompt and does not have an independent version history. The component ID `project-docs-manager-prompt` only avoids an ID collision; its version always mirrors the main skill.

## Use the prompt

Agents that cannot load a skill folder can read `PROMPT.md` directly as instructions. They do not need to run the builder.

Agents that support skill folders should normally use the main `project-docs-manager/` component instead.

## Regenerate the prompt

Run from the integrated repository root after changing `project-docs-manager/SKILL.md` or anything in `project-docs-manager/references/`:

```powershell
python prompts/project-docs-manager/scripts/build_all_in_one.py
```

The builder:

1. Reads the main skill's frontmatter and Markdown body.
2. Adds a preface identifying the skill and the prompt-only format.
3. Appends every reference in its fixed order with a `REFERENCE:` heading.
4. Writes `prompts/project-docs-manager/PROMPT.md`.

The default `--skill-dir` is `project-docs-manager/` in the integrated repository. The default `--out` is `prompts/project-docs-manager/PROMPT.md` in this component. Override either path explicitly when using an isolated or archived tree:

```powershell
python prompts/project-docs-manager/scripts/build_all_in_one.py `
  --skill-dir project-docs-manager `
  --out C:\path\to\output.md
```

Never edit `PROMPT.md` by hand. Edit the main skill sources and regenerate. The builder normalizes content while preserving meaningful differences and uses the platform newline format.

## Verification

From the integrated repository root:

```powershell
Push-Location project-docs-manager
python -m unittest discover -s scripts -p "test_*.py"
python scripts/acceptance.py --component-dir . --json C:\path\to\acceptance-report.json
Pop-Location
```

The acceptance harness invokes the relocated prompt builder and compares the generated prompt with the component artifact. CI performs the same generated-file consistency check. Keep the main skill tests, prompt builder, prompt artifact, and catalog metadata synchronized before release approval.
