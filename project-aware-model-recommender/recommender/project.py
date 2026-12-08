from __future__ import annotations

import os
import re
from collections import Counter
from pathlib import Path
from typing import Any

SKIP_DIRS = {
    ".git", ".svn", ".hg", "node_modules", "vendor", "dist", "build",
    "bin", "obj", ".venv", "venv", "env", "__pycache__", ".mypy_cache",
    ".pytest_cache", ".tox", "coverage", "target", "out", ".next",
    ".nuxt", ".turbo", ".cache", "secrets", "secret", "credentials",
    "keys", "certs", "certificates", "backups", "backup",
}
SKIP_FILE_NAMES = {
    ".env", ".env.local", ".env.production", "id_rsa", "id_ed25519",
    "known_hosts", "credentials", "credentials.json", "secrets.json",
    "secrets.yaml", "secrets.yml", "token", "tokens.json",
}
SAFE_MANIFESTS = {
    "package.json", "pyproject.toml", "requirements.txt", "go.mod", "cargo.toml",
    "pom.xml", "build.gradle", "build.gradle.kts", "composer.json",
}
EXTENSIONS = {
    ".py": "Python", ".pyi": "Python", ".ps1": "PowerShell", ".psm1": "PowerShell",
    ".psd1": "PowerShell", ".cs": "C#", ".fs": "F#", ".vb": "VB.NET",
    ".js": "JavaScript", ".jsx": "JavaScript", ".ts": "TypeScript", ".tsx": "TypeScript",
    ".java": "Java", ".kt": "Kotlin", ".go": "Go", ".rs": "Rust", ".cpp": "C++",
    ".c": "C", ".h": "C/C++", ".hpp": "C++", ".rb": "Ruby", ".php": "PHP",
    ".swift": "Swift", ".sql": "SQL", ".html": "HTML", ".css": "CSS",
    ".md": "Markdown", ".yml": "YAML", ".yaml": "YAML", ".json": "JSON",
}
MAX_FILES = 15000
MAX_DEPTH = 14
MAX_MANIFEST_BYTES = 128 * 1024


def _detect_agent(root: Path) -> dict[str, Any]:
    markers: list[str] = []
    if (root / ".opencode").exists() or (root / "opencode.json").exists() or (root / "opencode.jsonc").exists():
        markers.append("opencode")
    if (root / ".openclaude").exists() or (root / "openclaude.json").exists():
        markers.append("openclaude")
    if (root / ".claude" / "settings.json").exists() or (root / "CLAUDE.md").exists():
        markers.append("claude-code")
    if len(markers) == 1:
        return {"candidates": markers, "detected": markers[0], "confidence": "project-marker-only"}
    if len(markers) > 1:
        return {"candidates": markers, "detected": None, "confidence": "ambiguous"}
    return {"candidates": [], "detected": None, "confidence": "not-detected"}


def _manifest_hints(path: Path) -> dict[str, Any]:
    result: dict[str, Any] = {"framework_hints": [], "manifest_files": []}
    for name in SAFE_MANIFESTS:
        candidate = path / name
        try:
            if candidate.is_file() and not candidate.is_symlink() and candidate.stat().st_size <= MAX_MANIFEST_BYTES:
                text = candidate.read_text(encoding="utf-8", errors="replace")
                result["manifest_files"].append(name)
                low = text.lower()
                if name == "package.json":
                    for keyword, label in (("react", "React"), ("next", "Next.js"), ("vite", "Vite"), ("vue", "Vue"), ("svelte", "Svelte"), ("typescript", "TypeScript")):
                        if re.search(rf'["\']{re.escape(keyword)}["\']\s*:', low):
                            result["framework_hints"].append(label)
                elif name == "pyproject.toml":
                    for keyword, label in (("django", "Django"), ("fastapi", "FastAPI"), ("flask", "Flask"), ("pytest", "pytest")):
                        if keyword in low:
                            result["framework_hints"].append(label)
                elif name == "requirements.txt":
                    for keyword, label in (("django", "Django"), ("fastapi", "FastAPI"), ("flask", "Flask")):
                        if re.search(rf"^{keyword}(?:[<=>~!]|$)", low, re.M):
                            result["framework_hints"].append(label)
        except (OSError, UnicodeError):
            continue
    # Project-specific .NET manifests are identified by filename only.
    try:
        for item in path.iterdir():
            if item.is_file() and not item.is_symlink() and item.suffix.lower() in {".csproj", ".fsproj", ".vbproj", ".sln"}:
                result["manifest_files"].append(item.name)
                if item.suffix.lower() in {".csproj", ".fsproj", ".vbproj", ".sln"}:
                    result["framework_hints"].append(".NET")
    except OSError:
        pass
    result["framework_hints"] = sorted(set(result["framework_hints"]))
    return result


def inspect_project(project_path: str | Path) -> dict[str, Any]:
    """Read-only metadata profiler; skips symlinks and sensitive/large trees.

    It reads only a small allowlist of dependency manifests. It never reads
    source files, environment files, credentials, or executes project code.
    """
    root = Path(project_path).expanduser().resolve(strict=True)
    if not root.is_dir():
        raise ValueError("Project path must be a directory")
    extension_counts: Counter[str] = Counter()
    total_files = 0
    total_bytes = 0
    visited_dirs = 0
    truncated = False
    stack: list[tuple[Path, int]] = [(root, 0)]
    while stack:
        current, depth = stack.pop()
        if depth > MAX_DEPTH:
            truncated = True
            continue
        try:
            entries = list(os.scandir(current))
        except OSError:
            continue
        visited_dirs += 1
        for entry in entries:
            if entry.is_symlink():
                continue
            name = entry.name
            lower = name.lower()
            if entry.is_dir(follow_symlinks=False):
                if lower in SKIP_DIRS or lower.startswith(".venv"):
                    continue
                stack.append((Path(entry.path), depth + 1))
                continue
            if not entry.is_file(follow_symlinks=False) or lower in SKIP_FILE_NAMES or lower.startswith(".env"):
                continue
            if name.startswith("."):
                continue
            total_files += 1
            if total_files > MAX_FILES:
                truncated = True
                break
            ext = Path(name).suffix.lower()
            if ext in EXTENSIONS:
                extension_counts[EXTENSIONS[ext]] += 1
            try:
                total_bytes += entry.stat(follow_symlinks=False).st_size
            except OSError:
                pass
        if total_files > MAX_FILES:
            break
    language_counts = {k: v for k, v in extension_counts.most_common() if k not in {"Markdown", "JSON", "YAML", "HTML", "CSS"}}
    return {
        "project_root": str(root),
        "files_seen": min(total_files, MAX_FILES),
        "directories_seen": visited_dirs,
        "source_bytes_estimate": total_bytes,
        "approx_tokens_from_bytes": int(total_bytes / 4),
        "languages": language_counts,
        "file_types": dict(extension_counts.most_common()),
        "manifests": _manifest_hints(root),
        "agent_markers": _detect_agent(root),
        "truncated": truncated,
        "inspection_mode": "read-only; filenames, file metadata, and allowlisted manifests only; source files not read",
        "limitations": [
            "Byte-to-token count is a rough estimate, not tokenizer output.",
            "A root-level marker does not prove which agent is currently running; pass --agent explicitly.",
            "Nested project manifests are counted through file extensions but are not read for framework hints.",
        ],
    }
