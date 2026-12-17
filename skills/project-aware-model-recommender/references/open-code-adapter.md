# OpenCode Adapter

V1 supports OpenCode only. OpenCode's current custom provider format uses the root `providers` object. A provider entry can set `name`, `env` (the credential environment-variable names), `package`, `settings.baseURL` and `models`; each model uses `modelID`, `capabilities` and `limit` metadata. This follows the current OpenCode provider and model configuration documentation. Do not put credentials in `settings` or generated JSON.

The generator emits a separate JSON fragment and refuses to overwrite `opencode.json` or `opencode.jsonc`. It requires a cached exact provider/model match, sufficient free evidence (or explicit directory-claim override), positive tool-call metadata, known context, and a successful harmless API probe.

OpenCode skill installation path (cross-agent Agent Skills convention):

- Project: `.agents/skills/project-aware-model-recommender/SKILL.md`
- Global personal: `~/.agents/skills/project-aware-model-recommender/SKILL.md`
- OpenCode-specific global fallback: `%USERPROFILE%\.config\opencode\skills\project-aware-model-recommender\SKILL.md`

For Claude Code, which does not read `~/.agents/skills/` natively, add a symlink at `~/.claude/skills/project-aware-model-recommender` pointing to `~/.agents/skills/project-aware-model-recommender`.

Important: a model may appear in the `/models` picker but still fail tool calling, streaming, image handling or provider quota checks. The model's catalog metadata is a hypothesis until the exact route is probed and tested through OpenCode itself.

The route probe in V1 uses direct Chat Completions and does not equal a full OpenCode integration test. Full tool-call verification through the actual OpenCode runtime remains a V2 task.
