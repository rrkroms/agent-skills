#!/usr/bin/env python3
"""Deterministic acceptance checks for project-docs skill trees.

Python 3.8+, standard library only. The component is never used as an output
 directory. A stage is release-eligible only when every acceptance check PASSes;
NOT-VERIFIED is deliberately not a pass.

Usage:
    python scripts/acceptance.py --component-dir PATH --json REPORT.json
"""

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import tempfile

PASS = "PASS"
FAIL = "FAIL"
NOT_VERIFIED = "NOT-VERIFIED"
SELF_TEST_MODULE = "test_acceptance.py"
LOCAL_REFERENCE_RE = re.compile(
    r"(?<![A-Za-z0-9_.-])((?:references|scripts|extensions)/"
    r"[A-Za-z0-9_.\-/]+\.(?:md|py|json))")
UNIT_RESULT_MARKER = "ACCEPTANCE_UNIT_TEST_RESULT="
UNIT_TEST_RUNNER = r"""
import json
import sys
import unittest

suite = unittest.TestSuite()
loader = unittest.TestLoader()
for pattern in sys.argv[2:]:
    suite.addTests(loader.discover(sys.argv[1], pattern=pattern))
collected = suite.countTestCases()
result = unittest.TextTestRunner(verbosity=1).run(suite)
print("ACCEPTANCE_UNIT_TEST_RESULT=" + json.dumps({
    "collected": collected,
    "tests_run": result.testsRun,
    "failures": len(result.failures),
    "errors": len(result.errors),
    "skipped": len(result.skipped),
}, sort_keys=True))
sys.exit(0 if result.wasSuccessful() else 1)
"""


def check_result(check_id, status, available, evidence, details=None):
    """Return one stable, serializable acceptance result."""
    return {
        "id": check_id,
        "status": status,
        "available": bool(available),
        "evidence": evidence,
        "details": details or {},
    }


def normalized_bytes(path):
    """Normalize newlines without ignoring any other generated difference."""
    return path.read_bytes().replace(b"\r\n", b"\n").replace(b"\r", b"\n")


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def tree_snapshot(component):
    snapshot = {}
    for path in sorted(component.rglob("*")):
        if path.is_file():
            relative = path.relative_to(component).as_posix()
            snapshot[relative] = sha256(path.read_bytes())
    return snapshot


def tree_digest(snapshot):
    digest = hashlib.sha256()
    for name in sorted(snapshot):
        digest.update(name.encode("utf-8"))
        digest.update(b"\0")
        digest.update(snapshot[name].encode("ascii"))
        digest.update(b"\n")
    return digest.hexdigest()


def path_is_inside(path, directory):
    try:
        path.relative_to(directory)
        return True
    except ValueError:
        return False


def clean_output(text, component, workspace):
    """Remove random temporary paths from evidence without hiding failures."""
    if not text:
        return ""
    replacements = [
        (str(component), "<component>"),
        (str(workspace), "<workspace>"),
    ]
    for old, new in replacements:
        text = text.replace(old, new)
    return text.strip()


def execute(argv, cwd, component, workspace, timeout=120):
    """Run a real component entrypoint with bytecode writes disabled."""
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONHASHSEED"] = "0"
    try:
        process = subprocess.run(
            [str(part) for part in argv],
            cwd=str(cwd),
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            universal_newlines=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
        return {
            "returncode": process.returncode,
            "stdout": clean_output(process.stdout, component, workspace),
            "stderr": clean_output(process.stderr, component, workspace),
        }
    except subprocess.TimeoutExpired as error:
        stdout = error.stdout or ""
        stderr = error.stderr or ""
        if isinstance(stdout, bytes):
            stdout = stdout.decode("utf-8", "replace")
        if isinstance(stderr, bytes):
            stderr = stderr.decode("utf-8", "replace")
        return {
            "returncode": 124,
            "stdout": clean_output(stdout, component, workspace),
            "stderr": clean_output(stderr, component, workspace),
            "timeout": timeout,
        }
    except OSError as error:
        return {"returncode": 127, "stdout": "", "stderr": str(error)}


def parse_frontmatter(text):
    match = re.match(r"\A---\r?\n(.*?)\r?\n---\r?\n", text, re.S)
    if not match:
        return None
    return match.group(1)


def frontmatter_value(frontmatter, key):
    lines = frontmatter.splitlines()
    prefix = key + ":"
    for index, line in enumerate(lines):
        if not line.startswith(prefix):
            continue
        value = line[len(prefix):].strip()
        if value and value not in (">", ">-", ">+", "|", "|-", "|+"):
            return value.strip("'\""), lines[index + 1:]
        continuation = []
        for following in lines[index + 1:]:
            if following and not following[0].isspace():
                break
            if following.strip():
                continuation.append(following.strip())
        return " ".join(continuation), lines[index + 1:]
    return None, []


def local_references(text):
    """Find component-owned paths in code spans and Markdown link targets."""
    spans = re.findall(r"`([^`\n]+)`", text)
    spans.extend(re.findall(r"\[[^\]]*\]\(([^)]+)\)", text))
    references = set()
    for span in spans:
        for match in LOCAL_REFERENCE_RE.finditer(span):
            references.add(match.group(1))
    return sorted(references)


def check_skill(component):
    skill_path = component / "SKILL.md"
    if not skill_path.is_file():
        missing = check_result(
            "skill.entrypoint", FAIL, True,
            "Required entrypoint SKILL.md is missing.",
            {"path": "SKILL.md"})
        return [missing, check_result(
            "skill.frontmatter", NOT_VERIFIED, False,
            "Frontmatter cannot be inspected because SKILL.md is missing."),
            check_result(
                "skill.references", NOT_VERIFIED, False,
                "Local references cannot be inspected because SKILL.md is missing.")]

    results = [check_result(
        "skill.entrypoint", PASS, True, "Required entrypoint SKILL.md exists.",
        {"path": "SKILL.md", "sha256": sha256(skill_path.read_bytes())})]
    text = skill_path.read_text(encoding="utf-8", errors="replace")
    frontmatter = parse_frontmatter(text)
    if frontmatter is None:
        results.append(check_result(
            "skill.frontmatter", FAIL, True,
            "SKILL.md has no complete opening YAML frontmatter block delimited by --- lines."))
    else:
        name, _ = frontmatter_value(frontmatter, "name")
        description, _ = frontmatter_value(frontmatter, "description")
        problems = []
        if not name:
            problems.append("name is missing or empty")
        elif name not in ("project-docs-generator", "project-docs-manager"):
            problems.append("unsupported skill name %r" % name)
        if component.name in ("project-docs-generator", "project-docs-manager") and name != component.name:
            problems.append("name %r does not match component directory %r" % (name, component.name))
        if not description:
            problems.append("description is missing or has no inline/folded content")
        results.append(check_result(
            "skill.frontmatter", FAIL if problems else PASS, True,
            "; ".join(problems) if problems else
            "Frontmatter contains a valid skill name and a non-empty description.",
            {"name": name, "description_present": bool(description), "problems": problems}))

    references = local_references(text)
    missing = []
    unsafe = []
    for reference in references:
        pure = PurePosixPath(reference)
        if pure.is_absolute() or ".." in pure.parts:
            unsafe.append(reference)
        elif not (component / Path(*pure.parts)).is_file():
            missing.append(reference)
    problems = ["missing: " + name for name in missing] + ["unsafe: " + name for name in unsafe]
    results.append(check_result(
        "skill.references", FAIL if problems else PASS, True,
        ("Referenced local files are missing or unsafe: " + "; ".join(problems)) if problems else
        "All %d component-owned local files referenced by SKILL.md exist." % len(references),
        {"references": references, "missing": missing, "unsafe": unsafe}))
    return results


def check_all_in_one(component, workspace):
    prompt_builder = component.parent.parent / "prompts" / "project-docs-manager" / "scripts" / "build_all_in_one.py"
    builder = (prompt_builder if prompt_builder.is_file() else
               component / "scripts" / "build_all_in_one.py")
    if not builder.is_file():
        if (component.parent.parent / "prompts").is_dir() or not (component / "component.json").is_file():
            return check_result(
                "all_in_one.consistency", NOT_VERIFIED, False,
                "scripts/build_all_in_one.py is unavailable; generated consistency was not verified.")
        return check_result(
            "all_in_one.consistency", PASS, True,
            "No prompt component is present in this distribution; prompt-edition consistency is not applicable.")

    output = workspace / "generated.ALL-IN-ONE.md"
    process = execute(
        [sys.executable, builder, "--skill-dir", component, "--out", output],
        workspace, component, workspace)
    prompt_artifact = component.parent.parent / "prompts" / "project-docs-manager" / "PROMPT.md"
    artifacts = ([prompt_artifact] if prompt_artifact.is_file() else
                 sorted(component.glob("*.ALL-IN-ONE.md")))
    details = {
        "builder": "scripts/build_all_in_one.py",
        "builder_returncode": process["returncode"],
        "builder_stdout": process["stdout"],
        "builder_stderr": process["stderr"],
        "artifacts": [path.name for path in artifacts],
    }
    if process["returncode"] != 0 or not output.is_file():
        return check_result(
            "all_in_one.consistency", FAIL, True,
            "The existing all-in-one builder failed (exit %d)." % process["returncode"], details)
    if not artifacts:
        return check_result(
            "all_in_one.consistency", NOT_VERIFIED, False,
            "The builder succeeded, but the component has no checked-in *.ALL-IN-ONE.md to compare.",
            details)
    if len(artifacts) != 1:
        return check_result(
            "all_in_one.consistency", FAIL, True,
            "Multiple all-in-one artifacts make the consistency target ambiguous.", details)

    artifact = artifacts[0]
    generated_bytes = normalized_bytes(output)
    artifact_bytes = normalized_bytes(artifact)
    details["generated_sha256_normalized"] = sha256(generated_bytes)
    details["artifact_sha256_normalized"] = sha256(artifact_bytes)
    details["newline_comparison"] = "CRLF and CR normalized to LF; all other bytes significant"
    if generated_bytes != artifact_bytes:
        generated_lines = generated_bytes.splitlines()
        artifact_lines = artifact_bytes.splitlines()
        common = min(len(generated_lines), len(artifact_lines))
        difference = next((index for index in range(common)
                           if generated_lines[index] != artifact_lines[index]), common)
        details["first_difference_line"] = difference + 1
        details["generated_line_count"] = len(generated_lines)
        details["artifact_line_count"] = len(artifact_lines)
        return check_result(
            "all_in_one.consistency", FAIL, True,
            "Generated output differs from %s at normalized line %d." %
            (artifact.name, difference + 1), details)
    return check_result(
        "all_in_one.consistency", PASS, True,
        "The real builder regenerated %s exactly after newline normalization (SHA-256 %s)." %
        (artifact.name, details["artifact_sha256_normalized"]), details)


def check_unit_tests(component, workspace):
    scripts = component / "scripts"
    test_files = sorted(path.name for path in scripts.glob("test_*.py")
                        if path.name != SELF_TEST_MODULE)
    if not test_files:
        return check_result(
            "component.unit_tests", NOT_VERIFIED, False,
            "No component unit-test files are available; a pass is not assumed.",
            {"test_files": [], "excluded_harness_self_test": SELF_TEST_MODULE})

    process = execute(
        [sys.executable, "-c", UNIT_TEST_RUNNER, str(scripts)] + test_files,
        workspace, component, workspace, timeout=180)
    marker = None
    for line in process["stdout"].splitlines():
        if line.startswith(UNIT_RESULT_MARKER):
            marker = line[len(UNIT_RESULT_MARKER):]
    try:
        counts = json.loads(marker) if marker else None
    except ValueError:
        counts = None
    details = {
        "test_files": test_files,
        "excluded_harness_self_test": SELF_TEST_MODULE,
        "returncode": process["returncode"],
        "counts": counts,
    }
    if process["returncode"] != 0 or counts is None:
        details["stdout"] = process["stdout"]
        details["stderr"] = process["stderr"]
        return check_result(
            "component.unit_tests", FAIL, True,
            "The component unit-test runner failed or returned no parseable result (exit %d)." %
            process["returncode"], details)
    if counts.get("tests_run", 0) == 0:
        return check_result(
            "component.unit_tests", NOT_VERIFIED, False,
            "Unit-test files exist but discovery collected zero tests; a pass is not assumed.", details)
    if counts.get("failures") or counts.get("errors"):
        details["stdout"] = process["stdout"]
        details["stderr"] = process["stderr"]
        return check_result(
            "component.unit_tests", FAIL, True,
            "Component unit tests reported %(failures)d failures and %(errors)d errors." % counts,
            details)
    return check_result(
        "component.unit_tests", PASS, True,
        "%(tests_run)d component unit tests passed (%(skipped)d skipped); acceptance self-tests were excluded." % counts,
        details)


REFERENCE_DOCUMENT = """# Glossary

> Type: Reference · Status: implemented · Verified against: acceptance-fixture

## Purpose and scope

This glossary defines the fixture term used by the acceptance project.

## Definitions used in this file

| Term | Definition | Avoid |
|---|---|---|
| Widget | A deterministic test entity. | thingamajig |

## Specification

The implementation evidence is `src/app.py`.

## Algorithms

No algorithm is required for this fixture.

## Examples

The canonical term is Widget.

## Forbidden

Do not use the avoided synonym.

## Extension points

No extension points are defined.

## Open items

No open items remain.
"""

PLAN = """# Documentation plan

Approved: do all Creates + Updates
Docs folder: docs
Root exceptions: none
layout: flat - evidence: user: "acceptance fixture"

| # | File | Type | Action | Status | Target |
|---|---|---|---|---|---|
| 1 | GLOSSARY.md | Reference | Create | done | docs/GLOSSARY.md |
"""


def write_valid_fixture(project):
    docs = project / "docs"
    docs.mkdir(parents=True)
    (project / "src").mkdir()
    (project / "src" / "app.py").write_bytes(b"WIDGET = 'acceptance'\n")
    (docs / "GLOSSARY.md").write_bytes(REFERENCE_DOCUMENT.encode("utf-8"))
    (docs / "_PLAN.md").write_bytes(PLAN.encode("utf-8"))


def mutate_fixture(name, project):
    document = project / "docs" / "GLOSSARY.md"
    plan = project / "docs" / "_PLAN.md"
    if name == "plan_completeness":
        document.unlink()
    elif name == "plan_metadata":
        lines = plan.read_text(encoding="utf-8").splitlines()
        lines = [line for line in lines if not line.startswith(("Docs folder:", "Root exceptions:"))]
        plan.write_text("\n".join(lines) + "\n", encoding="utf-8")
    elif name == "layout":
        (project / "GLOSSARY.md").write_bytes(document.read_bytes())
    elif name == "approval":
        lines = plan.read_text(encoding="utf-8").splitlines()
        lines = [line for line in lines if not line.startswith("Approved:")]
        plan.write_text("\n".join(lines) + "\n", encoding="utf-8")
    elif name == "approval_scope":
        (project / "docs" / "ARCHITECTURE.md").write_bytes(
            b"# Unapproved architecture\n\nThis file has no approved plan row or required structure.\n")
    elif name == "broken_xrefs":
        with document.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write("\nSee MISSING_ACCEPTANCE_XREF.md for details.\n")
    elif name == "citations":
        with document.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write("\nThe missing implementation is `src/missing_acceptance.py`.\n")
    elif name == "secrets":
        with document.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write('\napi_key = "acceptanceSecret1234567890abcdef"\n')


def behavior_specs(source):
    """Declare capabilities from the supplied historical checker, not its commit name."""
    no_checker = not source
    capabilities = {
        "valid_fixture": bool(source),
        "plan_completeness": "PLAN_ROW_RE" in source and '"completeness"' in source,
        "plan_metadata": "DOCS_FOLDER_RE" in source and "ROOT_EXCEPTIONS_RE" in source,
        "layout": "managed doc written at the repository root" in source and '"layout"' in source,
        "approval": "Approved:" in source and '"approval"' in source,
        "approval_scope": "SCOPE_CHECKS" in source and '"outside"' in source,
        "broken_xrefs": '"xrefs"' in source and "TOKEN_RE" in source,
        "citations": "CITATION_RE" in source and '"citations"' in source,
        "secrets": "def find_secrets" in source and '"secrets"' in source,
    }
    expected = {
        "plan_completeness": {"check": "completeness", "level": "error"},
        "plan_metadata": {"check": "plan", "level": "error"},
        "layout": {"check": "layout", "level": "error"},
        "approval": {"check": "approval", "level": "warn"},
        "approval_scope": {"check": "sections", "level": "error", "scope": "outside"},
        "broken_xrefs": {"check": "xrefs", "level": "error"},
        "citations": {"check": "citations", "level": "warn"},
        "secrets": {"check": "secrets", "level": "error"},
    }
    specs = []
    for name in ("valid_fixture", "plan_completeness", "plan_metadata", "layout",
                 "approval", "approval_scope", "broken_xrefs", "citations", "secrets"):
        specs.append({
            "name": name,
            "available": False if no_checker else capabilities[name],
            "expected": expected.get(name),
        })
    return specs


def run_behavior_fixture(component, checker, workspace, spec):
    name = spec["name"]
    project = workspace / name / "project"
    project.mkdir(parents=True)
    write_valid_fixture(project)
    if name != "valid_fixture":
        mutate_fixture(name, project)
    process = execute(
        [sys.executable, checker,
         "--docs", project / "docs", "--root", project,
         "--plan", project / "docs" / "_PLAN.md", "--strict", "--json"],
        workspace, component, workspace)
    details = {
        "fixture": name,
        "expected": spec["expected"] or "a clean PASS with --strict",
        "returncode": process["returncode"],
    }
    try:
        payload = json.loads(process["stdout"])
    except ValueError:
        details["stdout"] = process["stdout"]
        details["stderr"] = process["stderr"]
        return check_result(
            "behavior." + name, FAIL, True,
            "The historical checker returned no parseable JSON (exit %d)." % process["returncode"],
            details)

    issues = payload.get("issues", [])
    details["checker_status"] = payload.get("status")
    details["summary"] = payload.get("summary", {})
    details["issue_count"] = len(issues)
    if name == "valid_fixture":
        passed = (process["returncode"] == 0 and payload.get("status") == PASS)
        if not passed:
            details["issues"] = issues
            details["stderr"] = process["stderr"]
        return check_result(
            "behavior.valid_fixture", PASS if passed else FAIL, True,
            "The real checker accepted the valid behavioral fixture with --strict." if passed else
            "The real checker rejected the valid behavioral fixture; see its issues.", details)

    expected = spec["expected"]
    matches = []
    for issue in issues:
        if issue.get("check") != expected["check"] or issue.get("level") != expected["level"]:
            continue
        if "scope" in expected and issue.get("scope") != expected["scope"]:
            continue
        matches.append(issue)
    details["matching_issues"] = matches
    passed = (process["returncode"] == 1 and payload.get("status") == FAIL and bool(matches))
    if not passed:
        details["issues"] = issues
        details["stderr"] = process["stderr"]
    return check_result(
        "behavior." + name, PASS if passed else FAIL, True,
        "The real checker detected %d expected %s issue(s) and failed under --strict." %
        (len(matches), expected["check"]) if passed else
        "The real checker did not produce the expected %s/%s detection and FAIL result." %
        (expected["check"], expected["level"]), details)


def check_behaviors(component, workspace):
    checker = component / "scripts" / "check_docs.py"
    source = checker.read_text(encoding="utf-8", errors="replace") if checker.is_file() else ""
    results = []
    behavior_workspace = workspace / "behavior"
    behavior_workspace.mkdir(parents=True, exist_ok=True)
    for spec in behavior_specs(source):
        check_id = "behavior." + spec["name"]
        if not spec["available"]:
            reason = ("scripts/check_docs.py is unavailable" if not source else
                      "the supplied historical checker does not implement this capability")
            results.append(check_result(
                check_id, NOT_VERIFIED, False,
                "Behavioral fixture not run: %s; no pass is assumed." % reason,
                {"fixture": spec["name"], "checker": "scripts/check_docs.py" if source else None}))
            continue
        fixture_workspace = behavior_workspace / spec["name"]
        fixture_workspace.mkdir(parents=True, exist_ok=True)
        results.append(run_behavior_fixture(
            component, checker, fixture_workspace, spec))
    return results


def summarize(checks):
    return {
        "total": len(checks),
        PASS: sum(1 for check in checks if check["status"] == PASS),
        FAIL: sum(1 for check in checks if check["status"] == FAIL),
        NOT_VERIFIED: sum(1 for check in checks if check["status"] == NOT_VERIFIED),
    }


def run_acceptance(component_dir):
    """Run all checks, using only temporary outputs outside the component."""
    component = Path(component_dir).resolve()
    before = tree_snapshot(component)
    with tempfile.TemporaryDirectory(prefix="project-docs-acceptance-") as temporary:
        workspace = Path(temporary).resolve()
        if path_is_inside(workspace, component):
            raise RuntimeError("temporary workspace must be outside the component")
        checks = []
        checks.extend(check_skill(component))
        checks.append(check_all_in_one(component, workspace))
        checks.append(check_unit_tests(component, workspace))
        checks.extend(check_behaviors(component, workspace))
    after = tree_snapshot(component)
    added = sorted(set(after) - set(before))
    removed = sorted(set(before) - set(after))
    changed = sorted(name for name in set(before) & set(after) if before[name] != after[name])
    unchanged = before == after
    checks.append(check_result(
        "component.unchanged", PASS if unchanged else FAIL, True,
        "The acceptance harness did not change component files." if unchanged else
        "Component files changed during acceptance; generated output must stay outside the component.",
        {"files": len(before), "sha256_tree": tree_digest(before),
         "added": added, "removed": removed, "changed": changed}))
    counts = summarize(checks)
    if counts[FAIL]:
        status = FAIL
    elif counts[NOT_VERIFIED]:
        status = NOT_VERIFIED
    else:
        status = PASS
    return {
        "schema": 1,
        "component_dir": str(component),
        "python": "%d.%d.%d" % sys.version_info[:3],
        "status": status,
        "release_eligible": status == PASS,
        "summary": counts,
        "scope_note": ("Release eligibility means only that every listed acceptance check passed. "
                       "It is not a claim of absolute bug-free behavior."),
        "checks": checks,
    }


def write_report(report, report_path):
    path = Path(report_path).resolve()
    component = Path(report["component_dir"]).resolve()
    if path_is_inside(path, component):
        raise ValueError("the JSON report must be outside the component directory")
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True) + "\n"
    path.write_bytes(payload.encode("utf-8"))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--component-dir", required=True,
                        help="archived project-docs-generator or project-docs-manager directory")
    parser.add_argument("--json", required=True, help="report path outside the component")
    args = parser.parse_args(argv)
    component = Path(args.component_dir).resolve()
    report_path = Path(args.json).resolve()
    if not component.is_dir():
        parser.error("component directory not found: %s" % component)
    if path_is_inside(report_path, component):
        parser.error("--json must name a path outside the component directory")
    report = run_acceptance(component)
    write_report(report, report_path)
    for result in report["checks"]:
        print("%-12s %-30s %s" % (result["status"], result["id"], result["evidence"]))
    counts = report["summary"]
    print("Overall: %s | release_eligible=%s | PASS=%d FAIL=%d NOT-VERIFIED=%d" %
          (report["status"], str(report["release_eligible"]).lower(),
           counts[PASS], counts[FAIL], counts[NOT_VERIFIED]))
    print("Report: %s" % report_path)
    return 0 if report["release_eligible"] else 1


if __name__ == "__main__":
    sys.exit(main())
