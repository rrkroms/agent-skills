#!/usr/bin/env python3
"""Validate component metadata and generate the deterministic root catalog."""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
import hashlib
import json
import os
from pathlib import Path, PurePosixPath, PureWindowsPath
import re
import sys
from typing import Any, Iterable, Sequence
from urllib.parse import urlsplit

COMPONENT_TYPES = ("skill", "agent", "prompt", "extension")
ID_PATTERN = r"^[a-z0-9]+(?:-[a-z0-9]+)*$"
# The official SemVer 2.0.0 expression, with ASCII-only numeric identifiers.
SEMVER_PATTERN = (
    r"^(?P<major>0|[1-9][0-9]*)\."
    r"(?P<minor>0|[1-9][0-9]*)\."
    r"(?P<patch>0|[1-9][0-9]*)"
    r"(?:-(?P<prerelease>(?:0|[1-9][0-9]*|[0-9]*[a-zA-Z-][0-9a-zA-Z-]*)"
    r"(?:\.(?:0|[1-9][0-9]*|[0-9]*[a-zA-Z-][0-9a-zA-Z-]*))*))?"
    r"(?:\+(?P<buildmetadata>[0-9a-zA-Z-]+(?:\.[0-9a-zA-Z-]+)*))?$"
)
SEMVER_RE = re.compile(SEMVER_PATTERN)
ID_RE = re.compile(ID_PATTERN)

COMPONENT_FIELDS = frozenset(("schema", "id", "type", "version", "entrypoint"))
LEGACY_FIELDS = frozenset(("schema", "legacy_components"))
LEGACY_RECORD_FIELDS = frozenset(("id", "type", "path", "entrypoint", "reason"))
EXTENSION_INDEX_FIELDS = frozenset(("schema", "extensions"))
EXTENSION_INDEX_ENTRY_FIELDS = frozenset(
    ("id", "version", "description", "source", "path", "ref", "files")
)
# Optional task-routing metadata (schema 1). Omitting a field means "no
# metadata". When present, each must be an array of non-empty, unique task
# phrases; `triggers` must additionally be non-empty because an extension
# that can never match is a configuration error.
EXTENSION_INDEX_ENTRY_OPTIONAL_FIELDS = frozenset(("triggers", "when_not_to_use"))
INSTALLED_LOCK_FIELDS = frozenset(("schema", "installed"))
INSTALLED_ENTRY_FIELDS = frozenset(("version", "ref", "files"))
REF_RE = re.compile(r"^[0-9a-f]{40}$")
SHA256_RE = re.compile(r"^sha256:[0-9a-f]{64}$")

# Manifest discovery is intentionally independent of legacy records. These are
# repository metadata, archived material, tests, caches, or generated output.
EXCLUDED_DIRECTORY_NAMES = frozenset(
    (
        "plan",
        "plans",
        "archive",
        "archives",
        "cache",
        "caches",
        "build",
        "dist",
        "out",
        "output",
        "outputs",
        "coverage",
        "htmlcov",
        "node_modules",
        "scripts",
        "schemas",
        "docs",
        "test",
        "tests",
        "fixture",
        "fixtures",
        "venv",
        "__pycache__",
    )
)


class ValidationError(Exception):
    """A metadata or filesystem validation error."""


@dataclass
class ValidationResult:
    """Validated catalog records and all diagnostics found during a scan."""

    components: list[dict[str, str]] = field(default_factory=list)
    legacy: list[dict[str, str]] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValidationError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def read_json(path: Path) -> Any:
    """Read UTF-8 JSON, rejecting duplicate object keys."""

    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        raise ValidationError(f"{path}: cannot read JSON: {exc}") from exc
    try:
        return json.loads(text, object_pairs_hook=_reject_duplicate_keys)
    except json.JSONDecodeError as exc:
        raise ValidationError(
            f"{path}: malformed JSON at line {exc.lineno}, column {exc.colno}: {exc.msg}"
        ) from exc
    except ValidationError as exc:
        raise ValidationError(f"{path}: {exc}") from exc


def is_semver(value: Any) -> bool:
    """Return whether *value* is an official SemVer 2.0.0 version string."""

    return isinstance(value, str) and SEMVER_RE.fullmatch(value) is not None


def validate_relative_path(value: Any, *, allow_dot: bool = False) -> str:
    """Return a canonical safe repository-relative POSIX path or raise."""

    if not isinstance(value, str) or not value:
        raise ValidationError("must be a non-empty string")
    if "\\" in value:
        raise ValidationError("must use forward slashes, not backslashes")
    if any(ord(character) < 32 or ord(character) == 127 for character in value):
        raise ValidationError("must not contain control characters")
    windows_path = PureWindowsPath(value)
    if windows_path.drive or windows_path.is_absolute():
        raise ValidationError("must be relative and must not contain a Windows drive")
    path = PurePosixPath(value)
    if path.is_absolute():
        raise ValidationError("must be relative")
    if value == ".":
        if allow_dot:
            return value
        raise ValidationError("must name a file below the component directory")
    if any(part == ".." for part in path.parts):
        raise ValidationError("must not contain '..' path segments")
    if path.as_posix() != value:
        raise ValidationError("must be a canonical path without '.' or redundant separators")
    return value


def _check_exact_fields(
    value: Any,
    fields: frozenset[str],
    context: str,
    errors: list[str],
    optional: frozenset[str] = frozenset(),
) -> bool:
    if not isinstance(value, dict):
        errors.append(f"{context}: expected a JSON object")
        return False
    allowed = fields | optional
    missing = sorted(fields - value.keys())
    additional = sorted(value.keys() - allowed)
    if missing:
        errors.append(f"{context}: missing required field(s): {', '.join(missing)}")
    if additional:
        errors.append(f"{context}: additional field(s) not allowed: {', '.join(additional)}")
    return not missing and not additional


def _check_schema(value: Any, context: str, errors: list[str]) -> None:
    if type(value) is not int or value != 1:
        errors.append(f"{context}: schema must be the integer 1")


def _check_id(value: Any, context: str, errors: list[str]) -> bool:
    if not isinstance(value, str) or ID_RE.fullmatch(value) is None:
        errors.append(
            f"{context}: id must contain lowercase alphanumeric segments separated by single hyphens"
        )
        return False
    return True


def _check_type(value: Any, context: str, errors: list[str]) -> bool:
    if not isinstance(value, str) or value not in COMPONENT_TYPES:
        errors.append(f"{context}: type must be one of {', '.join(COMPONENT_TYPES)}")
        return False
    return True


def _contained_path(root: Path, relative: str) -> Path:
    """Resolve a safe relative path and reject symlink escapes."""

    candidate = root.joinpath(*PurePosixPath(relative).parts)
    try:
        candidate.resolve(strict=False).relative_to(root.resolve())
    except (OSError, ValueError) as exc:
        raise ValidationError("resolves outside its allowed directory") from exc
    return candidate


def _reject_symlink_ancestors(base: Path, candidate: Path) -> None:
    try:
        relative = candidate.relative_to(base)
    except ValueError as exc:
        raise ValidationError("is outside its allowed directory") from exc
    current = base
    for part in relative.parts:
        current = current / part
        if current.is_symlink():
            raise ValidationError(f"contains a symlink: {current}")
        # is_symlink() does not identify every Windows reparse-point junction.
        # Containment is separately checked with resolve() by callers.


def _require_regular_file(root: Path, candidate: Path) -> None:
    """Require a contained regular file without symlinked path segments."""

    try:
        relative = candidate.relative_to(root).as_posix()
    except ValueError as exc:
        raise ValidationError("is outside its allowed directory") from exc
    _contained_path(root, relative)
    _reject_symlink_ancestors(root, candidate)
    if not candidate.exists():
        raise ValidationError("does not exist")
    if not candidate.is_file():
        raise ValidationError("is not a regular file")


def extract_changelog_section(text: str, version: str) -> str | None:
    """Extract an exact '## <version>' section, normalized to LF newlines."""

    lines = text.splitlines()
    heading = re.compile(r"^##[ \t]+" + re.escape(version) + r"[ \t]*$")
    start: int | None = None
    for index, line in enumerate(lines):
        if heading.fullmatch(line.strip()):
            start = index
            break
    if start is None:
        return None
    end = len(lines)
    for index in range(start + 1, len(lines)):
        # Subheadings (### and deeper) belong to this version's notes.
        if re.match(r"^#{1,2}(?:[ \t]+|$)", lines[index].lstrip()):
            end = index
            break
    return "\n".join(lines[start:end]).strip() + "\n"


def _validate_entrypoint(component_dir: Path, entrypoint: Any) -> tuple[Path | None, str | None]:
    try:
        relative = validate_relative_path(entrypoint)
        candidate = _contained_path(component_dir, relative)
        _reject_symlink_ancestors(component_dir, candidate)
    except ValidationError as exc:
        return None, f"invalid entrypoint: {exc}"
    if not candidate.exists():
        return None, f"entrypoint does not exist: {relative}"
    if not candidate.is_file():
        return None, f"entrypoint is not a regular file: {relative}"
    return candidate, None


def _excluded_directory(path: Path) -> bool:
    name = path.name
    # Hidden directories are metadata by convention. In particular this covers
    # .git, .github, editor settings, virtual environments, and tool caches.
    return name.startswith(".") or name.casefold() in EXCLUDED_DIRECTORY_NAMES


def discover_component_manifests(repo_root: Path) -> list[Path]:
    """Discover real component.json files recursively without following links."""

    root = Path(repo_root)
    if not root.is_dir():
        raise ValidationError(f"repository root is not a directory: {root}")

    def raise_walk_error(error: OSError) -> None:
        raise error

    manifests: list[Path] = []
    for current, directory_names, file_names in os.walk(
        root, topdown=True, onerror=raise_walk_error, followlinks=False
    ):
        current_path = Path(current)
        retained: list[str] = []
        for name in sorted(directory_names):
            candidate = current_path / name
            if candidate.is_symlink() or _excluded_directory(candidate):
                continue
            retained.append(name)
        directory_names[:] = retained
        if "component.json" in file_names:
            manifest = current_path / "component.json"
            if manifest.is_symlink():
                raise ValidationError(f"component manifest must not be a symlink: {manifest}")
            manifests.append(manifest)
    return sorted(manifests, key=lambda path: path.relative_to(root).as_posix())


def discover_conventional_assets(repo_root: Path) -> list[str]:
    """Discover conventional entrypoints as repository-relative POSIX paths."""

    root = Path(repo_root)
    assets: set[str] = set()

    def add_entrypoint(directory: Path, entrypoint: str) -> None:
        candidate = directory / entrypoint
        if candidate.is_file():
            assets.add(candidate.relative_to(root).as_posix())

    def add_component_directories(parent: Path, entrypoint: str) -> None:
        if parent.is_symlink() or not parent.is_dir():
            return
        for directory in parent.iterdir():
            if not directory.is_symlink() and directory.is_dir():
                add_entrypoint(directory, entrypoint)

    # Skills live either one directory below the repository root or below the
    # conventional skills/ directory. Other component kinds use an explicit
    # collection directory and one directory per asset.
    add_component_directories(root, "SKILL.md")
    add_component_directories(root / "skills", "SKILL.md")
    add_component_directories(root / "skill-extensions", "EXTENSION.md")
    add_component_directories(root / "agents", "AGENT.md")

    prompts = root / "prompts"
    if not prompts.is_symlink() and prompts.is_dir():
        for candidate in prompts.iterdir():
            if candidate.is_file() and candidate.suffix == ".md":
                assets.add(candidate.relative_to(root).as_posix())
            elif not candidate.is_symlink() and candidate.is_dir():
                # Other Markdown files in a prompt component are supporting
                # documentation, not independently discoverable prompts.
                add_entrypoint(candidate, "PROMPT.md")

    return sorted(assets)


def _validate_component(
    root: Path, manifest: Path
) -> tuple[dict[str, str] | None, str | None, list[str]]:
    context = manifest.relative_to(root).as_posix()
    errors: list[str] = []
    try:
        data = read_json(manifest)
    except ValidationError as exc:
        return None, None, [str(exc)]
    _check_exact_fields(data, COMPONENT_FIELDS, context, errors)
    if not isinstance(data, dict):
        return None, None, errors

    _check_schema(data.get("schema"), context, errors)
    valid_id = _check_id(data.get("id"), context, errors)
    valid_type = _check_type(data.get("type"), context, errors)
    version = data.get("version")
    valid_version = is_semver(version)
    if not valid_version:
        errors.append(f"{context}: version must be valid Semantic Versioning 2.0.0 syntax")

    component_dir = manifest.parent
    try:
        component_path = component_dir.relative_to(root).as_posix() or "."
        validate_relative_path(component_path, allow_dot=True)
        _contained_path(root, component_path)
    except ValidationError as exc:
        errors.append(f"{context}: unsafe component path: {exc}")
        component_path = ""

    entrypoint = data.get("entrypoint")
    _, entrypoint_error = _validate_entrypoint(component_dir, entrypoint)
    if entrypoint_error:
        errors.append(f"{context}: {entrypoint_error}")

    changelog = component_dir / "CHANGELOG.md"
    try:
        _require_regular_file(component_dir, changelog)
    except ValidationError as exc:
        errors.append(f"{context}: CHANGELOG.md is missing or unsafe: {exc}")
    else:
        if valid_version:
            try:
                changelog_text = changelog.read_text(encoding="utf-8")
            except (OSError, UnicodeError) as exc:
                errors.append(f"{context}: cannot read CHANGELOG.md: {exc}")
            else:
                if extract_changelog_section(changelog_text, version) is None:
                    errors.append(
                        f"{context}: CHANGELOG.md has no exact '## {version}' section "
                        "for the manifest version"
                    )

    version_path = component_dir / "VERSION"
    if version_path.is_symlink():
        errors.append(f"{context}: VERSION must not be a symlink")
    elif version_path.exists():
        if not version_path.is_file():
            errors.append(f"{context}: VERSION must be a regular file")
        else:
            try:
                disk_version = version_path.read_text(encoding="utf-8").strip()
            except (OSError, UnicodeError) as exc:
                errors.append(f"{context}: cannot read VERSION: {exc}")
            else:
                if isinstance(version, str) and disk_version != version:
                    errors.append(
                        f"{context}: VERSION value {disk_version!r} does not match version {version!r}"
                    )

    component_id = data.get("id") if valid_id else None
    required_valid = (
        not errors
        and valid_id
        and valid_type
        and valid_version
        and isinstance(entrypoint, str)
        and bool(component_path)
    )
    if not required_valid:
        return None, component_id, errors
    return (
        {
            "id": data["id"],
            "type": data["type"],
            "version": version,
            "path": component_path,
            "entrypoint": entrypoint,
            "tag": f"{data['type']}/{data['id']}/v{version}",
        },
        component_id,
        errors,
    )


def _validate_legacy_records(
    root: Path,
) -> tuple[list[dict[str, str]], dict[str, list[str]], list[str]]:
    path = root / "legacy-components.json"
    errors: list[str] = []
    records: list[dict[str, str]] = []
    id_locations: dict[str, list[str]] = {}
    if path.is_symlink():
        return records, id_locations, ["legacy-components.json must not be a symlink"]
    if not path.exists():
        return records, id_locations, errors
    try:
        data = read_json(path)
    except ValidationError as exc:
        return records, id_locations, [str(exc)]
    _check_exact_fields(data, LEGACY_FIELDS, "legacy-components.json", errors)
    if not isinstance(data, dict):
        return records, id_locations, errors
    _check_schema(data.get("schema"), "legacy-components.json", errors)
    raw_records = data.get("legacy_components")
    if not isinstance(raw_records, list):
        errors.append("legacy-components.json: legacy_components must be an array")
        return records, id_locations, errors

    for index, raw_record in enumerate(raw_records):
        context = f"legacy-components.json: legacy_components[{index}]"
        initial_error_count = len(errors)
        _check_exact_fields(raw_record, LEGACY_RECORD_FIELDS, context, errors)
        if not isinstance(raw_record, dict):
            continue
        valid_id = _check_id(raw_record.get("id"), context, errors)
        valid_type = _check_type(raw_record.get("type"), context, errors)
        reason = raw_record.get("reason")
        if not isinstance(reason, str) or not reason.strip():
            errors.append(f"{context}: reason must be a non-empty string")
        asset_path: Path | None = None
        asset_relative = raw_record.get("path")
        try:
            normalized_path = validate_relative_path(asset_relative, allow_dot=True)
            asset_path = _contained_path(root, normalized_path)
            if asset_path.is_symlink():
                raise ValidationError("component path must not be a symlink")
            if not asset_path.exists():
                raise ValidationError(f"path does not exist: {normalized_path}")
            if not asset_path.is_dir():
                raise ValidationError(f"path is not a directory: {normalized_path}")
            nested_manifest = asset_path / "component.json"
            if nested_manifest.exists() or nested_manifest.is_symlink():
                raise ValidationError(
                    f"legacy path must not also contain component.json: {normalized_path}"
                )
        except ValidationError as exc:
            errors.append(f"{context}: {exc}")
        entrypoint = raw_record.get("entrypoint")
        if asset_path is not None:
            _, entrypoint_error = _validate_entrypoint(asset_path, entrypoint)
            if entrypoint_error:
                errors.append(f"{context}: {entrypoint_error}")
        elif not isinstance(entrypoint, str):
            errors.append(f"{context}: entrypoint must be a string")

        if valid_id:
            id_locations.setdefault(raw_record["id"], []).append(f"legacy record {index}")
        if len(errors) == initial_error_count:
            records.append(
                {
                    "id": raw_record["id"],
                    "type": raw_record["type"],
                    "path": asset_relative,
                    "entrypoint": entrypoint,
                    "reason": reason,
                }
            )
    return records, id_locations, errors


def _validate_runtime_files(
    value: Any, context: str, errors: list[str]
) -> list[str] | None:
    if not isinstance(value, list) or not value:
        errors.append(f"{context}: files must be a non-empty array")
        return None
    valid = True
    files: list[str] = []
    seen: set[str] = set()
    for index, raw_name in enumerate(value):
        item_context = f"{context}: files[{index}]"
        try:
            name = validate_relative_path(raw_name)
            if PurePosixPath(name).suffix.casefold() != ".md":
                raise ValidationError("must name a Markdown (.md) file")
        except ValidationError as exc:
            errors.append(f"{item_context}: invalid runtime file: {exc}")
            valid = False
            continue
        if name in seen:
            errors.append(f"{item_context}: duplicate runtime file {name!r}")
            valid = False
        seen.add(name)
        files.append(name)
    return files if valid else None


def _validate_task_phrases(
    value: Any, field: str, context: str, errors: list[str], *, require_nonempty: bool
) -> None:
    """Validate an optional array of unique, non-empty task phrases."""

    if not isinstance(value, list) or (require_nonempty and not value):
        errors.append(f"{context}: {field} must be a non-empty array")
        return
    seen: set[str] = set()
    for index, phrase in enumerate(value):
        item_context = f"{context}: {field}[{index}]"
        if not isinstance(phrase, str) or not phrase.strip():
            errors.append(f"{item_context}: must be a non-empty string")
            continue
        if phrase in seen:
            errors.append(f"{item_context}: duplicate phrase {phrase!r}")
        seen.add(phrase)


def _validate_extension_index_entry(
    root: Path, raw_entry: Any, context: str, errors: list[str]
) -> dict[str, Any] | None:
    initial_error_count = len(errors)
    _check_exact_fields(
        raw_entry,
        EXTENSION_INDEX_ENTRY_FIELDS,
        context,
        errors,
        optional=EXTENSION_INDEX_ENTRY_OPTIONAL_FIELDS,
    )
    if not isinstance(raw_entry, dict):
        return None

    _check_id(raw_entry.get("id"), context, errors)
    if not is_semver(raw_entry.get("version")):
        errors.append(f"{context}: version must be valid Semantic Versioning 2.0.0 syntax")
    description = raw_entry.get("description")
    if not isinstance(description, str) or not description.strip():
        errors.append(f"{context}: description must be a non-empty string")
    for optional_field in sorted(EXTENSION_INDEX_ENTRY_OPTIONAL_FIELDS):
        if optional_field in raw_entry:
            _validate_task_phrases(
                raw_entry[optional_field],
                optional_field,
                context,
                errors,
                require_nonempty=(optional_field == "triggers"),
            )

    source = raw_entry.get("source")
    valid_source = isinstance(source, str) and bool(source)
    if valid_source:
        try:
            parsed_source = urlsplit(source)
            valid_source = parsed_source.scheme == "https" and bool(parsed_source.netloc)
        except ValueError:
            valid_source = False
    if not valid_source:
        errors.append(f"{context}: source must be an HTTPS URL")

    raw_path = raw_entry.get("path")
    try:
        normalized_path = validate_relative_path(raw_path)
        component_path = _contained_path(root, normalized_path)
        _reject_symlink_ancestors(root, component_path)
    except ValidationError as exc:
        errors.append(f"{context}: unsafe component path: {exc}")

    ref = raw_entry.get("ref")
    if not isinstance(ref, str) or REF_RE.fullmatch(ref) is None:
        errors.append(f"{context}: ref must be exactly 40 lowercase hexadecimal characters")
    _validate_runtime_files(raw_entry.get("files"), context, errors)

    if len(errors) != initial_error_count:
        return None
    return raw_entry


def _validate_installed_lock(
    root: Path,
    consumer: Path,
    index_entries: dict[str, dict[str, Any]],
    errors: list[str],
) -> None:
    lock_path = consumer / "extensions" / "installed.json"
    if not lock_path.exists() and not lock_path.is_symlink():
        return
    context = lock_path.relative_to(root).as_posix()
    try:
        _require_regular_file(root, lock_path)
    except ValidationError as exc:
        errors.append(f"{context}: lock file is missing or unsafe: {exc}")
        return
    try:
        data = read_json(lock_path)
    except ValidationError as exc:
        errors.append(str(exc))
        return
    _check_exact_fields(data, INSTALLED_LOCK_FIELDS, context, errors)
    if not isinstance(data, dict):
        return
    _check_schema(data.get("schema"), context, errors)
    installed = data.get("installed")
    if not isinstance(installed, dict):
        errors.append(f"{context}: installed must be a JSON object")
        return

    for extension_id, raw_entry in sorted(installed.items()):
        entry_context = f"{context}: installed[{extension_id!r}]"
        _check_exact_fields(raw_entry, INSTALLED_ENTRY_FIELDS, entry_context, errors)
        if not isinstance(raw_entry, dict):
            continue
        index_entry = index_entries.get(extension_id)
        if index_entry is None:
            errors.append(f"{entry_context}: id does not exist as a valid unique index entry")
            continue
        if raw_entry.get("version") != index_entry["version"]:
            errors.append(f"{entry_context}: version does not match the index entry")
        if raw_entry.get("ref") != index_entry["ref"]:
            errors.append(f"{entry_context}: ref does not match the index entry")

        locked_files = raw_entry.get("files")
        if not isinstance(locked_files, dict):
            errors.append(f"{entry_context}: files must be a JSON object")
            continue
        expected_names = set(index_entry["files"])
        actual_names = set(locked_files)
        if actual_names != expected_names:
            missing = sorted(expected_names - actual_names)
            unexpected = sorted(actual_names - expected_names)
            details = []
            if missing:
                details.append(f"missing: {', '.join(missing)}")
            if unexpected:
                details.append(f"unexpected: {', '.join(unexpected)}")
            errors.append(
                f"{entry_context}: files must exactly match index runtime files "
                f"({'; '.join(details)})"
            )

        for name, expected_digest in sorted(locked_files.items()):
            file_context = f"{entry_context}: files[{name!r}]"
            try:
                normalized_name = validate_relative_path(name)
                if PurePosixPath(normalized_name).suffix.casefold() != ".md":
                    raise ValidationError("must name a Markdown (.md) file")
            except ValidationError as exc:
                errors.append(f"{file_context}: unsafe installed payload path: {exc}")
                continue
            if (
                not isinstance(expected_digest, str)
                or SHA256_RE.fullmatch(expected_digest) is None
            ):
                errors.append(
                    f"{file_context}: hash must be 'sha256:' followed by 64 lowercase "
                    "hexadecimal characters"
                )
                continue
            if name not in expected_names:
                continue

            payload = consumer / "extensions" / extension_id
            payload = payload.joinpath(*PurePosixPath(normalized_name).parts)
            payload_context = payload.relative_to(root).as_posix()
            try:
                _require_regular_file(root, payload)
            except ValidationError as exc:
                errors.append(
                    f"{file_context}: installed payload {payload_context!r} "
                    f"is missing or unsafe: {exc}"
                )
                continue
            try:
                content = payload.read_bytes()
            except OSError as exc:
                errors.append(f"{file_context}: cannot read installed payload: {exc}")
                continue
            normalized_content = content.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
            actual_digest = "sha256:" + hashlib.sha256(normalized_content).hexdigest()
            if actual_digest != expected_digest:
                errors.append(
                    f"{file_context}: installed payload {payload_context!r} has SHA-256 drift"
                )


def _validate_consumer_extensions(
    root: Path, components: Sequence[dict[str, str]]
) -> list[str]:
    """Validate top-level consumers using the extensions/index.json convention."""

    errors: list[str] = []
    components_by_id: dict[str, list[dict[str, str]]] = {}
    for record in components:
        components_by_id.setdefault(record["id"], []).append(record)
    try:
        top_level = sorted(root.iterdir(), key=lambda path: path.name)
    except OSError as exc:
        return [f"consumer extension discovery failed: {exc}"]

    for consumer in top_level:
        if consumer.is_symlink() or not consumer.is_dir():
            continue
        index_path = consumer / "extensions" / "index.json"
        if not index_path.exists() and not index_path.is_symlink():
            continue
        context = index_path.relative_to(root).as_posix()
        try:
            _require_regular_file(root, index_path)
        except ValidationError as exc:
            errors.append(f"{context}: index file is missing or unsafe: {exc}")
            continue
        try:
            data = read_json(index_path)
        except ValidationError as exc:
            errors.append(str(exc))
            continue
        _check_exact_fields(data, EXTENSION_INDEX_FIELDS, context, errors)
        if not isinstance(data, dict):
            continue
        _check_schema(data.get("schema"), context, errors)
        raw_extensions = data.get("extensions")
        if not isinstance(raw_extensions, list):
            errors.append(f"{context}: extensions must be an array")
            continue

        id_locations: dict[str, list[int]] = {}
        for index, raw_entry in enumerate(raw_extensions):
            if not isinstance(raw_entry, dict):
                continue
            extension_id = raw_entry.get("id")
            if isinstance(extension_id, str) and ID_RE.fullmatch(extension_id):
                id_locations.setdefault(extension_id, []).append(index)
        duplicate_ids = {
            extension_id for extension_id, locations in id_locations.items() if len(locations) > 1
        }
        for extension_id in sorted(duplicate_ids):
            locations = ", ".join(str(index) for index in id_locations[extension_id])
            errors.append(
                f"{context}: duplicate extension id {extension_id!r} at indexes {locations}"
            )

        index_entries: dict[str, dict[str, Any]] = {}
        for index, raw_entry in enumerate(raw_extensions):
            entry_context = f"{context}: extensions[{index}]"
            entry = _validate_extension_index_entry(root, raw_entry, entry_context, errors)
            if entry is None or entry["id"] in duplicate_ids:
                continue
            extension_id = entry["id"]
            index_entries[extension_id] = entry
            matches = components_by_id.get(extension_id, [])
            if len(matches) != 1:
                errors.append(
                    f"{entry_context}: id must match exactly one validated root component; "
                    f"found {len(matches)}"
                )
                continue
            component = matches[0]
            if component["type"] != "extension":
                errors.append(
                    f"{entry_context}: matching root component must have type 'extension'"
                )
            if component["version"] != entry["version"]:
                errors.append(f"{entry_context}: version does not match the root component")
            if component["path"] != entry["path"]:
                errors.append(f"{entry_context}: path does not match the root component")
            if component["entrypoint"] not in entry["files"]:
                errors.append(
                    f"{entry_context}: files must include root component entrypoint "
                    f"{component['entrypoint']!r}"
                )

        _validate_installed_lock(root, consumer, index_entries, errors)
    return errors


def validate_repository(repo_root: Path | str) -> ValidationResult:
    """Validate all discovered components and explicit legacy records."""

    result = ValidationResult()
    root = Path(repo_root).resolve()
    try:
        manifests = discover_component_manifests(root)
    except (OSError, ValidationError) as exc:
        result.errors.append(f"component discovery failed: {exc}")
        return result

    component_ids: dict[str, list[str]] = {}
    invalid_component_directories: set[str] = set()
    for manifest in manifests:
        record, component_id, errors = _validate_component(root, manifest)
        result.errors.extend(errors)
        if record is not None:
            result.components.append(record)
        else:
            invalid_component_directories.add(manifest.parent.relative_to(root).as_posix())
        if component_id is not None:
            component_ids.setdefault(component_id, []).append(
                manifest.relative_to(root).as_posix()
            )

    legacy, legacy_ids, legacy_errors = _validate_legacy_records(root)
    result.legacy.extend(legacy)
    result.errors.extend(legacy_errors)

    try:
        conventional_assets = discover_conventional_assets(root)
    except OSError as exc:
        result.errors.append(f"conventional asset discovery failed: {exc}")
        conventional_assets = []
    covered_assets = {
        (PurePosixPath(record["path"]) / record["entrypoint"]).as_posix()
        for record in (*result.components, *result.legacy)
    }
    for asset in conventional_assets:
        if asset in covered_assets:
            continue
        # An invalid manifest already has actionable metadata errors. Do not
        # additionally require a valid record to cover its conventional asset.
        if PurePosixPath(asset).parent.as_posix() in invalid_component_directories:
            continue
        result.errors.append(
            f"unregistered asset {asset!r}: conventional entrypoint must be covered "
            "exactly by a validated component record or an explicit legacy record"
        )

    for component_id, locations in sorted(component_ids.items()):
        if len(locations) > 1:
            result.errors.append(
                f"duplicate component id {component_id!r}: {', '.join(sorted(locations))}"
            )
    for legacy_id, locations in sorted(legacy_ids.items()):
        if len(locations) > 1:
            result.errors.append(
                f"duplicate legacy id {legacy_id!r}: {', '.join(sorted(locations))}"
            )
    for shared_id in sorted(component_ids.keys() & legacy_ids.keys()):
        result.errors.append(
            f"id {shared_id!r} is declared by both a component and a legacy record"
        )

    result.errors.extend(_validate_consumer_extensions(root, result.components))
    result.components.sort(key=lambda record: record["id"])
    result.legacy.sort(key=lambda record: record["id"])
    return result


def generate_catalog(
    components: Iterable[dict[str, Any]], legacy_components: Iterable[dict[str, Any]] = ()
) -> dict[str, Any]:
    """Build deterministic catalog data from validated component records."""

    component_data = [
        {
            "id": record["id"],
            "type": record["type"],
            "version": record["version"],
            "path": record["path"],
            "entrypoint": record["entrypoint"],
            # Prompt components are metadata-only and are never tagged or packaged.
            "tag": (
                None
                if record["type"] == "prompt"
                else record.get(
                    "tag", f"{record['type']}/{record['id']}/v{record['version']}"
                )
            ),
        }
        for record in components
    ]
    legacy_data = [
        {
            "id": record["id"],
            "type": record["type"],
            "path": record["path"],
            "entrypoint": record["entrypoint"],
            "reason": record["reason"],
        }
        for record in legacy_components
    ]
    component_data.sort(key=lambda record: record["id"])
    legacy_data.sort(key=lambda record: record["id"])
    return {"schema": 1, "components": component_data, "legacy": legacy_data}


def serialize_catalog(catalog: dict[str, Any]) -> bytes:
    """Serialize catalog bytes canonically (two-space indentation and LF)."""

    return (json.dumps(catalog, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def catalog_error(repo_root: Path | str, catalog: dict[str, Any]) -> str | None:
    """Return catalog drift, accepting only CRLF/lone-CR normalization to LF."""

    root = Path(repo_root).resolve()
    path = root / "catalog.json"
    if path.is_symlink():
        return "catalog.json must not be a symlink"
    if not path.exists():
        return "catalog.json is missing; run validate_components.py --write-catalog"
    if not path.is_file():
        return "catalog.json is not a regular file"
    try:
        actual = path.read_bytes()
    except OSError as exc:
        return f"cannot read catalog.json: {exc}"
    expected = serialize_catalog(catalog)
    # Generation always writes UTF-8 LF. A Windows checkout may convert those
    # newlines to CRLF, so compare after normalizing both CRLF and lone CR;
    # every other byte difference remains significant.
    normalized_actual = actual.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    if normalized_actual != expected:
        return (
            "catalog.json does not exactly match generated content after "
            "line-ending normalization; run validate_components.py --write-catalog"
        )
    return None


def write_catalog(repo_root: Path | str, catalog: dict[str, Any]) -> Path:
    """Write catalog bytes after the caller has validated all source records."""

    root = Path(repo_root).resolve()
    path = root / "catalog.json"
    if path.is_symlink():
        raise ValidationError("catalog.json must not be a symlink")
    if path.exists() and not path.is_file():
        raise ValidationError("catalog.json is not a regular file")
    path.write_bytes(serialize_catalog(catalog))
    return path


def _print_legacy_warnings(records: Sequence[dict[str, str]]) -> None:
    for record in sorted(records, key=lambda item: item["id"]):
        print(
            f"LEGACY warning: {record['type']}/{record['id']} at {record['path']}: "
            f"{record['reason']}"
        )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=Path(__file__).resolve().parents[1],
        help="repository root (defaults to the parent of scripts/)",
    )
    parser.add_argument(
        "--write-catalog",
        action="store_true",
        help="write catalog.json after all source metadata validates",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    root = args.repo_root.resolve()
    result = validate_repository(root)
    _print_legacy_warnings(result.legacy)
    if result.errors:
        for error in result.errors:
            print(f"ERROR: {error}", file=sys.stderr)
        print(
            f"Validation failed with {len(result.errors)} error(s); catalog.json was not written.",
            file=sys.stderr,
        )
        return 1

    catalog = generate_catalog(result.components, result.legacy)
    if args.write_catalog:
        try:
            path = write_catalog(root, catalog)
        except (OSError, ValidationError) as exc:
            print(f"ERROR: cannot write catalog.json: {exc}", file=sys.stderr)
            return 1
        print(f"Wrote generated catalog: {path}")
    else:
        drift = catalog_error(root, catalog)
        if drift:
            print(f"ERROR: {drift}", file=sys.stderr)
            return 1

    print(
        f"SUCCESS: validated {len(result.components)} component(s) and "
        f"{len(result.legacy)} legacy asset(s); catalog.json is up to date."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
