#!/usr/bin/env python3
"""Assemble and publish a component release-integration branch.

Automates the deterministic part of docs/AGENT_RELEASE_WORKFLOW.md:

1. Create an integration branch from the base ref (default origin/master).
2. Merge the dedicated component branch with ``--no-ff -s ours``, stopping
   before the commit, and restore only the component path from the component
   branch so every unrelated path is preserved.
3. Verify that the staged change touches only the component path and that the
   integrated component tree matches the component branch exactly.
4. Commit the merge, regenerate ``catalog.json`` in the integrated tree, and
   re-run the validator.
5. Run the root test suite and the component's own unit tests.
6. Optionally push the branch and open the release PR.

The script never pushes to ``master``, never creates tags, and never
publishes a GitHub Release. Merge, tag, and release approval stays with the
human approver per docs/RELEASING.md.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Sequence

REPO_ROOT = Path(__file__).resolve().parent.parent


class IntegrationError(Exception):
    """A release-integration precondition or step failed."""


def run(command: Sequence[str], cwd: Path, *, capture: bool = True) -> str:
    """Run a command, echoing it first; raise IntegrationError on failure."""
    print("+ " + " ".join(str(part) for part in command), flush=True)
    process = subprocess.run(
        [str(part) for part in command],
        cwd=str(cwd),
        capture_output=capture,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if capture and process.stdout.strip():
        print(process.stdout.rstrip(), flush=True)
    if process.returncode != 0:
        detail = (process.stderr or process.stdout or "").strip()
        raise IntegrationError(
            f"command failed (exit {process.returncode}): "
            f"{' '.join(str(part) for part in command)}\n{detail}"
        )
    return process.stdout


def parse_component_version(manifest_text: str) -> str:
    """Extract the version from a component.json document."""
    try:
        manifest = json.loads(manifest_text)
    except json.JSONDecodeError as exc:
        raise IntegrationError(f"component.json is not valid JSON: {exc}") from exc
    version = manifest.get("version") if isinstance(manifest, dict) else None
    if not isinstance(version, str) or not version.strip():
        raise IntegrationError("component.json does not declare a version")
    return version


def component_branch_name(component: str, version: str) -> str:
    return f"integration/{component}-v{version}"


def assert_component_only(staged: Sequence[str], component_path: str) -> None:
    """Reject any staged path outside the component directory."""
    prefix = component_path.replace("\\", "/").rstrip("/") + "/"
    outside = [path for path in staged if not path.startswith(prefix)]
    if outside:
        raise IntegrationError(
            "staged change touches paths outside the component: "
            + ", ".join(outside)
        )
    if not staged:
        raise IntegrationError("the merge staged no component changes")


def build_plan(
    component_path: str,
    component_branch: str,
    base: str,
    branch_name: str,
    push: bool,
    open_pr: bool,
) -> list[str]:
    """Return the ordered step list; also used by --dry-run and the tests."""
    steps = [
        f"git fetch origin (and prune stale refs)",
        f"git switch -c {branch_name} {base}",
        f"git merge --no-ff --no-commit -s ours {component_branch}",
        f"git restore --source={component_branch} --staged --worktree -- {component_path}",
        "verify staged paths stay inside the component directory",
        f"verify the component tree matches {component_branch} exactly",
        "commit the merge",
        "python scripts/validate_components.py --write-catalog",
        "python scripts/validate_components.py",
        "commit catalog.json when it changed",
        "python -m unittest discover -s scripts -p 'test_*.py' (root suite)",
        f"python -m unittest discover in {component_path} (component suite)",
    ]
    if push:
        steps.append(f"git push -u origin {branch_name}")
    if open_pr:
        steps.append("gh pr create (release PR; merge/tag/release still need approval)")
    return steps


def read_branch_manifest_version(root: Path, component_branch: str, component_path: str) -> str:
    posix_path = component_path.replace("\\", "/")
    show = run(
        ["git", "show", f"{component_branch}:{posix_path}/component.json"], root
    )
    return parse_component_version(show)


def catalog_entry_path(root: Path, component: str) -> str:
    catalog = json.loads((root / "catalog.json").read_text(encoding="utf-8"))
    for entry in catalog.get("components", []):
        if entry.get("id") == component:
            path = entry.get("path")
            if not isinstance(path, str) or not path:
                raise IntegrationError(f"catalog entry for {component} has no path")
            return path
    raise IntegrationError(f"component {component!r} is not registered in catalog.json")


def commit_merge(root: Path, message: str) -> None:
    run(["git", "commit", "-m", message], root)


def commit_catalog(root: Path, message: str) -> None:
    run(["git", "add", "--", "catalog.json"], root)
    run(["git", "commit", "-m", message], root)


def open_release_pr(
    root: Path, component: str, version: str, branch_name: str, verification: list[str]
) -> str:
    gh = shutil.which("gh")
    if not gh:
        raise IntegrationError("gh CLI not found; push the branch and open the PR manually")
    body_lines = [
        f"## Summary",
        "",
        f"- Release-integration branch for `{component} {version}`, assembled by "
        "`scripts/release_integration.py` from the dedicated component branch.",
        "- Merge of the component branch with `--no-ff -s ours`; only the component path "
        "changed, and the integrated tree matches the component branch exactly.",
        "- `catalog.json` regenerated in the integrated tree.",
        "",
        "## Verification",
        "",
    ]
    body_lines.extend(f"- {line}" for line in verification)
    body_lines += [
        "",
        "Merge, tag, and GitHub Release still require the combined merge-and-release "
        "approval per docs/AGENT_RELEASE_WORKFLOW.md.",
    ]
    body = "\n".join(body_lines) + "\n"
    body_path = None
    try:
        with tempfile.NamedTemporaryFile(
            "w", suffix=".md", delete=False, encoding="utf-8", newline="\n"
        ) as handle:
            handle.write(body)
            body_path = handle.name
        run(
            [
                gh, "pr", "create",
                "--base", "master",
                "--head", branch_name,
                "--title", f"release: {component} {version}",
                "--body-file", body_path,
            ],
            root,
        )
    finally:
        if body_path:
            Path(body_path).unlink(missing_ok=True)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--component", required=True, help="component id from catalog.json")
    parser.add_argument("--component-branch", required=True, help="dedicated component branch")
    parser.add_argument("--base", default="origin/master", help="base ref (default origin/master)")
    parser.add_argument("--branch-name", default=None, help="override the integration branch name")
    parser.add_argument("--push", action="store_true", help="push the integration branch")
    parser.add_argument("--pr", action="store_true", help="open the release PR (implies --push)")
    parser.add_argument("--dry-run", action="store_true", help="print the plan without executing")
    args = parser.parse_args(argv)

    root = REPO_ROOT
    open_pr = args.pr
    push = args.push or open_pr

    component_path = catalog_entry_path(root, args.component).replace("\\", "/")
    version = read_branch_manifest_version(root, args.component_branch, component_path)
    branch_name = args.branch_name or component_branch_name(args.component, version)

    if args.dry_run:
        for step in build_plan(component_path, args.component_branch, args.base, branch_name, push, open_pr):
            print(step)
        return 0

    verification: list[str] = []
    merge_started = False
    try:
        dirty = subprocess.run(
            ["git", "status", "--porcelain", "--untracked-files=no"],
            cwd=str(root), capture_output=True, text=True,
        ).stdout.strip()
        if dirty:
            raise IntegrationError("worktree has uncommitted tracked changes; commit or stash first")
        run(["git", "fetch", "--all", "--prune", "--tags"], root)
        run(["git", "rev-parse", "--verify", args.component_branch], root)
        run(["git", "rev-parse", "--verify", args.base], root)
        run(["git", "switch", "-c", branch_name, args.base], root)
        merge_started = True
        run(["git", "merge", "--no-ff", "--no-commit", "-s", "ours", args.component_branch], root)
        run(
            ["git", "restore", f"--source={args.component_branch}",
             "--staged", "--worktree", "--", component_path],
            root,
        )
        staged = [line for line in run(
            ["git", "diff", "--cached", "--name-only"], root
        ).splitlines() if line.strip()]
        assert_component_only(staged, component_path)
        verification.append(f"{len(staged)} staged path(s), all inside {component_path}/")
        equality = subprocess.run(
            ["git", "diff", "--cached", "--quiet", args.component_branch, "--", component_path],
            cwd=str(root),
        )
        if equality.returncode != 0:
            raise IntegrationError("integrated component tree differs from the component branch")
        verification.append("integrated component tree matches the component branch exactly")
        commit_merge(root, (
            f"merge: release {args.component} {version}\n\n"
            f"Integrate {args.component_branch} with --no-ff for the {version} release; "
            "only the component path changed and the integrated tree matches the "
            "component branch exactly."
        ))
        verification.append("merge committed")
        merge_started = False

        run([sys.executable, "scripts/validate_components.py", "--write-catalog"], root)
        run([sys.executable, "scripts/validate_components.py"], root)
        catalog_changed = subprocess.run(
            ["git", "status", "--porcelain", "--", "catalog.json"],
            cwd=str(root), capture_output=True, text=True,
        ).stdout.strip()
        if catalog_changed:
            commit_catalog(root, (
                f"chore(catalog): register {args.component} {version}\n\n"
                "Regenerate catalog.json in the integrated tree for the release."
            ))
            verification.append("catalog.json regenerated and committed")
        else:
            verification.append("catalog.json already up to date")

        test = subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", "scripts",
             "-p", "test_*.py"],
            cwd=str(root), capture_output=True, text=True, encoding="utf-8",
            errors="replace",
        )
        tail = "\n".join((test.stdout or test.stderr).strip().splitlines()[-3:])
        print(tail, flush=True)
        if test.returncode != 0:
            raise IntegrationError(f"root test suite failed:\n{tail}")
        verification.append("root test suite passed")
        component_test = subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", "scripts",
             "-p", "test_*.py"],
            cwd=str(root / component_path), capture_output=True, text=True,
            encoding="utf-8", errors="replace",
        )
        tail = "\n".join((component_test.stdout or component_test.stderr).strip().splitlines()[-3:])
        print(tail, flush=True)
        if component_test.returncode != 0:
            raise IntegrationError(f"component test suite failed:\n{tail}")
        verification.append("component test suite passed")
    except IntegrationError:
        if merge_started:
            subprocess.run(["git", "merge", "--abort"], cwd=str(root), capture_output=True)
        raise

    if push:
        run(["git", "push", "-u", "origin", branch_name], root)
        verification.append(f"branch pushed as {branch_name}")
    if open_pr:
        open_release_pr(root, args.component, version, branch_name, verification)
        verification.append("release PR opened")

    print("\nIntegration branch ready. Request the combined merge-and-release approval; "
          "tag and release happen only after approval.")
    for line in verification:
        print(f"- {line}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except IntegrationError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        sys.exit(1)
