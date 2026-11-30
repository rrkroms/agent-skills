# Future Agent Adapters

## OpenClaude

OpenClaude means the Gitlawb/OpenClaude project, not Anthropic Claude Code. Before implementing its adapter, audit the exact installed release for provider registration, `/provider` and `/model` flows, `agentModels`, `agentRouting`, secret handling and config precedence. Preserve user settings and never write plaintext API keys into settings files.

## Anthropic Claude Code

Claude Code is a separate host. Do not treat a generic OpenAI Chat Completions endpoint as compatible. The adapter must accept only protocols and provider arrangements explicitly supported by the current Claude Code documentation/provider terms. Reject unsupported non-Claude model routes rather than trying to fake Anthropic compatibility.

## Common adapter contract

V1 provides explicit host-export usage intake via `usage import` (`recommender/telemetry.py`). It is the supported intake boundary: a future host plugin may export usage events, but the engine never intercepts traffic or reads hidden session stores by itself.

V1 also generates review-only configuration fragments for OpenClaude and Claude Code via `render-agent` (`recommender/adapters.py`). These fragments reuse strict free-evidence and probe gates, never modify active configuration, and do not prove host-native tool calling, streaming or multimodal support. Audit the installed host version's schema before any manual merge.

Each adapter should expose:

- runtime/project detection with confidence and ambiguity;
- supported protocol matrix;
- provider/model config schema and precedence;
- current model lookup where the host exposes it;
- context/usage telemetry availability;
- non-mutating config preview;
- diff/backup/approval workflow;
- host-native integration test for tool calls, streaming and multimodal input;
- rollback plan.

Do not implement an adapter solely from a shared `SKILL.md` format. Verify the host's actual extension and provider APIs first.
