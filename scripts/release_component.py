#!/usr/bin/env python3
"""Verify component-scoped tags and build deterministic component releases."""

from __future__ import annotations

import argparse
import hashlib
import os
from pathlib import Path, PurePosixPath
import stat
import sys
from typing import Any, Sequence
import zipfile

try:  # Direct execution: python scripts/release_component.py
    from validate_components import (
        SEMVER_RE,
        ValidationError,
        catalog_error,
        extract_changelog_section,
        generate_catalog,
        read_json,
        validate_relative_path,
        validate_repository,
    )
except ImportError:  # Package import in tests or other tooling.
    from scripts.validate_components import (
        SEMVER_RE,
        ValidationError,
        catalog_error,
        extract_changelog_section,
        generate_catalog,
        read_json,
        validate_relative_path,
        validate_repository,
    )

FIXED_ZIP_TIMESTAMP = (1980, 1, 1, 0, 0, 0)
TAG_PREFIX = "refs/tags/"
SECRET_KEY_SUFFIXES = frozenset((".pem", ".key", ".p12", ".pfx"))
CACHE_FILE_SUFFIXES = frozenset((".pyc", ".pyo", ".pyd", ".cache"))
CACHE_FILE_NAMES = frozenset((".ds_store", "thumbs.db", "desktop.ini", ".coverage"))
REJECTED_DIRECTORY_NAMES = frozenset(
    (
        "secrets",
        "credentials",
        "cache",
        "caches",
        "__pycache__",
        ".pytest_cache",
        ".mypy_cache",
        ".ruff_cache",
        ".cache",
        ".tox",
        ".nox",
        ".git",
    )
)


class ReleaseError(Exception):
    """A tag, component, or packaging validation failure."""


def normalize_tag(tag: str) -> str:
    """Accept a component tag with or without Git's refs/tags/ prefix."""

    return tag[len(TAG_PREFIX) :] if tag.startswith(TAG_PREFIX) else tag


def _load_reviewed_catalog(repo_root: Path) -> dict[str, Any]:
    """Revalidate sources, then load (never synthesize) the reviewed catalog."""

    result = validate_repository(repo_root)
    if result.errors:
        details = "\n".join(f"  - {error}" for error in result.errors)
        raise ReleaseError(f"component validation failed:\n{details}")
    generated = generate_catalog(result.components, result.legacy)
    drift = catalog_error(repo_root, generated)
    if drift:
        raise ReleaseError(drift)
    try:
        catalog = read_json(repo_root / "catalog.json")
    except ValidationError as exc:
        raise ReleaseError(str(exc)) from exc
    return catalog


def _record_for_tag(catalog: dict[str, Any], tag: str) -> dict[str, Any]:
    normalized = normalize_tag(tag)
    matches = [record for record in catalog["components"] if record["tag"] == normalized]
    if len(matches) != 1:
        raise ReleaseError(f"tag does not match exactly one catalog component: {normalized}")
    return matches[0]


def _record_for_component(catalog: dict[str, Any], component_id: str) -> dict[str, Any]:
    matches = [record for record in catalog["components"] if record["id"] == component_id]
    if len(matches) == 1:
        return matches[0]
    if any(record["id"] == component_id for record in catalog["legacy"]):
        raise ReleaseError(f"legacy component {component_id!r} cannot be packaged")
    raise ReleaseError(f"component id is not present in catalog.json: {component_id}")


def verify_tag(repo_root: Path | str, tag: str) -> dict[str, Any]:
    """Return the catalog record matched by a tag or raise ReleaseError."""

    root = Path(repo_root).resolve()
    catalog = _load_reviewed_catalog(root)
    record = _record_for_tag(catalog, tag)
    # Validate the expected syntax independently of catalog string comparison.
    normalized = normalize_tag(tag)
    expected = f"{record['type']}/{record['id']}/v{record['version']}"
    if normalized != expected or SEMVER_RE.fullmatch(record["version"]) is None:
        raise ReleaseError(f"tag does not match component metadata: {normalized}")
    return dict(record)


def _validate_release_file_name(relative: PurePosixPath) -> None:
    name = relative.name
    folded_name = name.casefold()
    if folded_name == ".env" or folded_name.startswith(".env."):
        raise ReleaseError(f"secret-bearing .env file is not allowed: {relative.as_posix()}")
    if relative.suffix.casefold() in SECRET_KEY_SUFFIXES:
        raise ReleaseError(f"private-key file suffix is not allowed: {relative.as_posix()}")
    if relative.suffix.casefold() in CACHE_FILE_SUFFIXES or folded_name in CACHE_FILE_NAMES:
        raise ReleaseError(f"cache file is not allowed: {relative.as_posix()}")


def _scan_component(component_dir: Path) -> tuple[list[PurePosixPath], dict[PurePosixPath, Path]]:
    """Collect safe regular files and directories without following symlinks."""

    if component_dir.is_symlink() or not component_dir.is_dir():
        raise ReleaseError(f"catalog component path is not a real directory: {component_dir}")
    root = component_dir.resolve()
    directories: list[PurePosixPath] = []
    files: dict[PurePosixPath, Path] = {}

    def raise_walk_error(error: OSError) -> None:
        raise error

    for current, directory_names, file_names in os.walk(
        component_dir, topdown=True, onerror=raise_walk_error, followlinks=False
    ):
        current_path = Path(current)
        retained: list[str] = []
        for name in sorted(directory_names):
            candidate = current_path / name
            relative = PurePosixPath(candidate.relative_to(component_dir).as_posix())
            folded_name = name.casefold()
            if folded_name in REJECTED_DIRECTORY_NAMES:
                raise ReleaseError(
                    f"secret, credential, VCS, or cache directory is not allowed: "
                    f"{relative.as_posix()}/"
                )
            if candidate.is_symlink():
                raise ReleaseError(f"symlinked directory is not allowed: {relative.as_posix()}")
            try:
                resolved = candidate.resolve(strict=True)
                resolved.relative_to(root)
                validate_relative_path(relative.as_posix())
            except (OSError, ValueError, ValidationError) as exc:
                raise ReleaseError(f"unsafe component directory: {relative.as_posix()}") from exc
            if not resolved.is_dir():
                raise ReleaseError(f"not a regular directory: {relative.as_posix()}")
            directories.append(relative)
            retained.append(name)
        directory_names[:] = retained

        for name in sorted(file_names):
            candidate = current_path / name
            relative = PurePosixPath(candidate.relative_to(component_dir).as_posix())
            if candidate.is_symlink():
                raise ReleaseError(f"symlinked file is not allowed: {relative.as_posix()}")
            try:
                validate_relative_path(relative.as_posix())
                resolved = candidate.resolve(strict=True)
                resolved.relative_to(root)
            except (OSError, ValueError, ValidationError) as exc:
                raise ReleaseError(f"unsafe component file: {relative.as_posix()}") from exc
            if not candidate.is_file() or not stat.S_ISREG(resolved.stat().st_mode):
                raise ReleaseError(f"not a regular file: {relative.as_posix()}")
            _validate_release_file_name(relative)
            files[relative] = candidate
    return directories, files


def _zip_info(name: str, *, directory: bool) -> zipfile.ZipInfo:
    info = zipfile.ZipInfo(name, FIXED_ZIP_TIMESTAMP)
    info.create_system = 3
    info.compress_type = zipfile.ZIP_STORED if directory else zipfile.ZIP_DEFLATED
    if directory:
        info.external_attr = (stat.S_IFDIR | 0o755) << 16 | 0x10
    else:
        info.external_attr = (stat.S_IFREG | 0o644) << 16
    return info


def _write_archive(
    archive_path: Path,
    component_id: str,
    directories: list[PurePosixPath],
    files: dict[PurePosixPath, Path],
) -> list[str]:
    archive_entries: dict[str, tuple[Path | None, bool]] = {
        f"{component_id}/": (None, True)
    }
    for relative in directories:
        archive_entries[f"{component_id}/{relative.as_posix()}/"] = (None, True)
    for relative, source in files.items():
        archive_entries[f"{component_id}/{relative.as_posix()}"] = (source, False)
    names = sorted(archive_entries)
    with zipfile.ZipFile(
        archive_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9
    ) as archive:
        for name in names:
            source, is_directory = archive_entries[name]
            info = _zip_info(name, directory=is_directory)
            data = b"" if is_directory else source.read_bytes()  # type: ignore[union-attr]
            archive.writestr(info, data, compress_type=info.compress_type, compresslevel=9)
    return names


def _inspect_archive(
    archive_path: Path, component_id: str, expected_names: list[str]
) -> None:
    """Prove that the written archive contains exactly the selected component."""

    try:
        with zipfile.ZipFile(archive_path, "r") as archive:
            names = archive.namelist()
            damaged = archive.testzip()
            if damaged is not None:
                raise ReleaseError(f"archive CRC validation failed for: {damaged}")
    except zipfile.BadZipFile as exc:
        raise ReleaseError(f"written archive is invalid: {archive_path}") from exc
    if names != expected_names or names != sorted(names):
        raise ReleaseError("archive entries differ from the deterministic component file list")
    if f"{component_id}/" not in names:
        raise ReleaseError("archive is missing its single top-level component directory")
    for name in names:
        path = PurePosixPath(name)
        if (
            not name.startswith(f"{component_id}/")
            or path.is_absolute()
            or ".." in path.parts
            or "." in path.parts
            or "\\" in name
        ):
            raise ReleaseError(f"archive contains an unrelated or unsafe path: {name}")
    top_level = {PurePosixPath(name).parts[0] for name in names}
    if top_level != {component_id}:
        raise ReleaseError("archive does not have exactly one top-level component directory")


def _check_output_location(component_dir: Path, output_dir: Path) -> None:
    try:
        output_dir.resolve(strict=False).relative_to(component_dir.resolve())
    except ValueError:
        return
    raise ReleaseError("output directory must not be inside the component being packaged")


def _append_github_outputs(
    archive: Path,
    checksum: Path,
    notes: Path,
    record: dict[str, Any],
) -> None:
    destination = os.environ.get("GITHUB_OUTPUT")
    if not destination:
        return
    prerelease = SEMVER_RE.fullmatch(record["version"]).group("prerelease") is not None
    values = {
        "archive": str(archive.resolve()),
        "checksum": str(checksum.resolve()),
        "notes": str(notes.resolve()),
        "component": record["id"],
        "version": record["version"],
        "tag": record["tag"],
        "prerelease": "true" if prerelease else "false",
    }
    try:
        with Path(destination).open("a", encoding="utf-8", newline="\n") as output:
            for key, value in values.items():
                if "\n" in value or "\r" in value:
                    raise ReleaseError(f"cannot write multiline GITHUB_OUTPUT value: {key}")
                output.write(f"{key}={value}\n")
    except OSError as exc:
        raise ReleaseError(f"cannot append GITHUB_OUTPUT: {exc}") from exc


def package_component(
    repo_root: Path | str,
    *,
    output_dir: Path | str,
    tag: str | None = None,
    component: str | None = None,
) -> tuple[Path, Path, Path, dict[str, Any]]:
    """Package one reviewed catalog component and return outputs plus its record."""

    if (tag is None) == (component is None):
        raise ReleaseError("select exactly one of tag or component")
    root = Path(repo_root).resolve()
    catalog = _load_reviewed_catalog(root)
    record = dict(
        _record_for_tag(catalog, tag) if tag is not None else _record_for_component(catalog, component)  # type: ignore[arg-type]
    )
    if record["type"] == "prompt":
        raise ReleaseError("prompt components are metadata-only and cannot be packaged")
    # Paths are taken from the reviewed catalog only. Source validation above has
    # proved that this record and its current manifest agree exactly.
    component_dir = root.joinpath(*PurePosixPath(record["path"]).parts)
    directories, files = _scan_component(component_dir)

    changelog = component_dir / "CHANGELOG.md"
    if changelog.is_symlink() or not changelog.is_file():
        raise ReleaseError(f"component changelog is missing or unsafe: {changelog}")
    try:
        changelog_text = changelog.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        raise ReleaseError(f"cannot read component changelog: {exc}") from exc
    notes_text = extract_changelog_section(changelog_text, record["version"])
    if notes_text is None:
        raise ReleaseError(
            f"CHANGELOG.md has no exact '## {record['version']}' section for this release"
        )

    destination = Path(output_dir)
    _check_output_location(component_dir, destination)
    if destination.is_symlink():
        raise ReleaseError("output directory must not be a symlink")
    try:
        destination.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise ReleaseError(f"cannot create output directory: {exc}") from exc
    if not destination.is_dir():
        raise ReleaseError(f"output path is not a directory: {destination}")

    base_name = f"{record['id']}-{record['version']}"
    archive = destination / f"{base_name}.zip"
    checksum = destination / f"{base_name}.sha256"
    notes = destination / "release-notes.md"
    for output in (archive, checksum, notes):
        if output.is_symlink():
            raise ReleaseError(f"refusing to overwrite symlinked output: {output}")

    try:
        expected_names = _write_archive(archive, record["id"], directories, files)
        _inspect_archive(archive, record["id"], expected_names)
        digest = hashlib.sha256(archive.read_bytes()).hexdigest()
        checksum.write_text(f"{digest}  {archive.name}\n", encoding="utf-8", newline="\n")
        notes.write_text(notes_text, encoding="utf-8", newline="\n")
    except (OSError, zipfile.BadZipFile) as exc:
        raise ReleaseError(f"cannot write release outputs: {exc}") from exc

    _append_github_outputs(archive, checksum, notes, record)
    return archive, checksum, notes, record


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=None, help=argparse.SUPPRESS)
    subparsers = parser.add_subparsers(dest="command", required=True)

    verify = subparsers.add_parser("verify-tag", help="verify a proposed component tag")
    verify.add_argument("--repo-root", dest="command_repo_root", type=Path, default=None)
    verify.add_argument("--tag", required=True, help="component tag, optionally refs/tags/-prefixed")

    package = subparsers.add_parser("package", help="build a deterministic component package")
    package.add_argument("--repo-root", dest="command_repo_root", type=Path, default=None)
    selection = package.add_mutually_exclusive_group(required=True)
    selection.add_argument("--tag", help="component tag, optionally refs/tags/-prefixed")
    selection.add_argument("--component", help="component ID from catalog.json")
    package.add_argument("--output-dir", type=Path, required=True)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    root = (
        args.command_repo_root
        or args.repo_root
        or Path(__file__).resolve().parents[1]
    ).resolve()
    try:
        if args.command == "verify-tag":
            record = verify_tag(root, args.tag)
            print(
                f"SUCCESS: verified {record['tag']} for {record['id']} "
                f"version {record['version']}."
            )
            return 0
        archive, checksum, notes, record = package_component(
            root,
            tag=args.tag,
            component=args.component,
            output_dir=args.output_dir,
        )
    except (ReleaseError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    print(f"Archive: {archive}")
    print(f"Checksum: {checksum}")
    print(f"Release notes: {notes}")
    print(f"SUCCESS: packaged {record['tag']} ({record['id']} {record['version']}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
