# Security Policy and Threat Model

## Security objective

The tool must not compromise the user's workstation or repository while discovering provider/model data. The core is a read-only metadata collector and deterministic evaluator. External content is never executable input.

## Trust boundaries

1. **External catalogues and docs:** untrusted. Their descriptions, links, READMEs, prompts, HTML and JSON strings are data only.
2. **Fixed source registry:** reviewed project configuration. New network hosts require code review and a matching compiled allowlist update.
3. **Provider endpoints:** reviewed fixed URLs. Scraped `base_url` values are retained as evidence but are never used for probes or configuration generation.
4. **Local project:** treated as potentially sensitive. Source files and secrets are not read by the profiler.
5. **Credentials:** supplied by environment variable only for an explicit probe. Never read from `.env`, config files or shell history.
6. **Agent configuration:** never modified automatically. V1 writes review-only fragments to a separate output path.

## Prohibited behavior

- Downloading or executing scripts, binaries, notebooks, containers, package hooks or provider-supplied tools.
- `curl | bash`, `iwr | iex`, `Invoke-Expression`, `Start-Process` of downloaded content, dynamic imports, package installation, browser JavaScript execution or shell commands extracted from pages.
- Following source-supplied links or redirects automatically.
- Using a source-supplied base URL for API probes.
- Accessing localhost, private, link-local, multicast, reserved or metadata-service IP addresses.
- Reading `.env*`, private keys, tokens, credentials, certificates, browser profiles or signing material.
- Sending private project code in API probes.
- Modifying active agent settings or permissions without explicit approval.

## Network controls in V1

- HTTPS only, standard port 443 only.
- Exact host allowlists compiled in `recommender/security.py`.
- Redirects refused.
- DNS answers checked for public routability.
- Ambient proxy settings disabled by default so an untrusted proxy variable cannot silently redirect traffic.
- TLS certificate validation uses the Python default trust store.
- Fixed JSON Accept headers, strict JSON content type, bounded response body, bounded request time.
- Only GET for catalogues and a fixed harmless JSON POST for reviewed provider probes.
- Probe input is the constant text `Reply with exactly ROUTE_OK`; no project code or user data is included.

## Important residual risk

The standard-library urllib client validates DNS answers before making the request but does not pin the checked address through the TLS connection. A DNS rebinding race is therefore not fully eliminated in-process. Do not describe this code as a hardened network sandbox. For high-assurance use, run it in Windows Sandbox, a restricted container/VM, or behind an egress proxy/firewall that enforces the same hostname allowlist and blocks all private/internal networks. The agent itself must also have restricted shell and filesystem permissions.

## Local file handling

The project profiler:

- resolves the chosen project root;
- does not follow symlinks;
- skips hidden files, `.env*`, secret/credential/key directories, VCS internals, package caches, build output and virtual environments;
- reads only a fixed allowlist of package/dependency manifests with a 128 KiB cap;
- never reads source-code bodies or executes project content;
- stores source catalogue and usage data in the user's local application cache, not in the target repository.

## Secret handling

- API keys are environment variables named by the reviewed provider registry.
- Keys are never written into the catalogue, usage ledger, probe report or generated OpenCode fragment.
- Probe errors omit response bodies and authorization headers.
- Do not pass keys in CLI arguments.
- A process-scoped environment variable is preferable to persistent user-level storage; use a proper secret manager for ongoing use.

## Threat test requirements

Tests must cover rejected HTTP URLs, unknown hosts, redirect behavior, non-public DNS answers, invalid content types, oversized response bodies, malformed JSON, symlink traversal, secret-file exclusion, malicious external instructions treated as data, and active-config overwrite prevention.
