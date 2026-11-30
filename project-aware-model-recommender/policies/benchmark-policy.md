# Benchmark Evidence Policy

## Separate model quality from provider delivery

- Model quality: code correctness, issue resolution, reasoning, instruction following, tool selection and long-context performance.
- Provider delivery: latency, time-to-first-token, tokens/second, HTTP errors, 429s, uptime, region availability and quota behavior.
- Agent compatibility: function/tool-call success through the actual host agent and adapter.

Never merge these into one opaque score.

## Benchmark provenance fields

Every imported or internally measured result must record:

- benchmark ID and task version;
- model creator, canonical model ID, revision/snapshot;
- provider and exact route/model ID;
- agent/harness and version;
- prompt/configuration and decoding settings;
- tools/environment and task dataset version;
- sample count and scoring procedure;
- date, region and hardware/serving details when known;
- raw result artifact hash and evidence URL;
- whether results are first-party, third-party published, or independently reproduced.

## Comparability rules

SWE-bench, Aider, BFCL and Terminal-Bench measure different capabilities. Do not compare their raw scores directly or rank models by copying leaderboard numbers without matching model versions and harnesses. Small sample sizes and preview model revisions must be labelled.

V1 registers benchmark references but does not scrape score tables. Until a parser and provenance validator exists, missing benchmark data stays missing.
