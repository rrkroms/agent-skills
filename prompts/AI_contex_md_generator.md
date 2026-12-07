You are a senior engineer doing a thorough code audit. Your task is to generate a GEMINI.md file for this codebase — a reference document specifically for GEMINI Code (an AI coding assistant) that needs to understand this project deeply enough to make correct changes without asking obvious questions.

Analyze the codebase and produce a GEMINI.md with the following sections. Only include a section if there's real substance to put in it — no filler.

---

**1. Overview**
One tight paragraph: what this project does, who it's for, key constraints or non-obvious design decisions (e.g. "no third-party deps", "targets Android only", "single source of truth is X file").

**2. Module / File Layout**
A table or annotated list of every significant file/module and what it owns. Don't just list filenames — describe *what logic lives there*. If a module has important functions, name them.

**3. Key Data Flows or Execution Paths**
Walk through the most important runtime flows (e.g. "how a command goes from CLI input to exec"). Numbered steps. Include error handling branches where they matter.

**4. Important Constants, Config, and Paths**
Table of paths, env vars, config keys — with their meaning and any platform-conditional values. Flag anything that differs between environments (e.g. Termux vs Linux, dev vs prod).

**5. Data / Storage Layout**
How data is stored on disk or in memory. Directory structures, file formats, naming conventions. Include migration or legacy format notes if relevant.

**6. Non-Obvious Behavior and Gotchas**
The stuff that will burn someone if they don't know it. Edge cases, platform quirks, things that look wrong but are intentional, things that are wrong and haven't been fixed yet.

**7. Commands / API Surface**
All commands, subcommands, flags, or API methods. Include aliases. Flag which are platform-conditional.

**8. Architecture Decisions and Constraints**
Explicit design rules: what this codebase deliberately does NOT do, why certain approaches were chosen, what invariants must hold. This is the section that prevents regressions.

---

Rules for writing this document:
- Be precise, not general. "Uses SHA-256 for layer integrity" is better than "uses hashing".
- Write for an AI that reads fast and needs to retrieve facts under pressure — not for a human onboarding doc.
- Use tables where there are multiple items with consistent attributes.
- Use inline code for all identifiers, paths, constants, and command names.
- Do not write anything you're not sure about. Omit rather than speculate.
- Keep prose tight. No intros, no summaries, no "as you can see".