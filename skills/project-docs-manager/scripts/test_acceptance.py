#!/usr/bin/env python3
"""Fast, isolated tests for the historical acceptance harness."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import acceptance  # noqa: E402

COMPONENT = Path(__file__).resolve().parent.parent
HARNESS = Path(__file__).resolve().parent / "acceptance.py"


class AcceptanceHarnessTest(unittest.TestCase):
    def copy_component(self, parent):
        component = parent / "project-docs-manager"
        shutil.copytree(
            COMPONENT, component,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        prompt_artifact = parent / "prompts" / "project-docs-manager" / "PROMPT.md"
        prompt_builder_source = (COMPONENT.parent.parent / "prompts" / "project-docs-manager" /
                                 "scripts" / "build_all_in_one.py")
        if prompt_builder_source.is_file():
            prompt_artifact.parent.mkdir(parents=True, exist_ok=True)
            prompt_builder = parent / "prompts" / "project-docs-manager" / "scripts" / "build_all_in_one.py"
            prompt_builder.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(prompt_builder_source, prompt_builder)
            subprocess.run(
                [sys.executable, str(prompt_builder),
                 "--skill-dir", str(component), "--out", str(prompt_artifact)],
                check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        return component

    def results_by_id(self, results):
        return {result["id"]: result for result in results}

    def test_current_copy_is_eligible_and_unchanged(self):
        with tempfile.TemporaryDirectory(prefix="acceptance-self-test-") as temporary:
            root = Path(temporary)
            component = self.copy_component(root)
            before = acceptance.tree_snapshot(component)
            report_path = root / "reports" / "acceptance.json"
            env = os.environ.copy()
            env["PYTHONDONTWRITEBYTECODE"] = "1"
            process = subprocess.run(
                [sys.executable, str(HARNESS), "--component-dir", str(component),
                 "--json", str(report_path)],
                cwd=str(root), env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                universal_newlines=True, encoding="utf-8", errors="replace", timeout=180)
            self.assertEqual(process.returncode, 0, process.stdout + process.stderr)
            report = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertEqual(report["status"], acceptance.PASS)
            self.assertTrue(report["release_eligible"])
            self.assertFalse(report["summary"][acceptance.FAIL])
            self.assertFalse(report["summary"][acceptance.NOT_VERIFIED])
            unit = self.results_by_id(report["checks"])["component.unit_tests"]
            self.assertEqual(unit["details"]["counts"]["tests_run"], 45)
            self.assertEqual(acceptance.tree_snapshot(component), before)
            self.assertFalse(acceptance.path_is_inside(report_path, component))

    def test_prompt_builder_default_source_path(self):
        with tempfile.TemporaryDirectory(prefix="acceptance-builder-default-") as temporary:
            root = Path(temporary)
            prompt_artifact = root / "prompts" / "project-docs-manager" / "PROMPT.md"
            prompt_builder = (COMPONENT.parent.parent / "prompts" / "project-docs-manager" /
                              "scripts" / "build_all_in_one.py")
            if not prompt_builder.is_file():
                self.skipTest("prompt builder is not part of this distribution")
            process = subprocess.run(
                [sys.executable, str(prompt_builder), "--out", str(prompt_artifact)],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                universal_newlines=True, encoding="utf-8", errors="replace", timeout=30)
            self.assertEqual(process.returncode, 0, process.stdout + process.stderr)
            self.assertTrue(prompt_artifact.is_file())

    def test_missing_entrypoint_fails(self):
        with tempfile.TemporaryDirectory(prefix="acceptance-self-test-") as temporary:
            component = self.copy_component(Path(temporary))
            (component / "SKILL.md").unlink()
            results = self.results_by_id(acceptance.check_skill(component))
            self.assertEqual(results["skill.entrypoint"]["status"], acceptance.FAIL)
            self.assertEqual(results["skill.frontmatter"]["status"], acceptance.NOT_VERIFIED)
            self.assertEqual(results["skill.references"]["status"], acceptance.NOT_VERIFIED)

    def test_missing_reference_fails(self):
        with tempfile.TemporaryDirectory(prefix="acceptance-self-test-") as temporary:
            component = self.copy_component(Path(temporary))
            (component / "references" / "catalog.md").unlink()
            results = self.results_by_id(acceptance.check_skill(component))
            reference_check = results["skill.references"]
            self.assertEqual(reference_check["status"], acceptance.FAIL)
            self.assertIn("references/catalog.md", reference_check["details"]["missing"])

    def test_behavioral_failure_is_not_accepted(self):
        with tempfile.TemporaryDirectory(prefix="acceptance-self-test-") as temporary:
            root = Path(temporary)
            component = self.copy_component(root)
            checker = component / "scripts" / "check_docs.py"
            source = checker.read_text(encoding="utf-8")
            weakened = source.replace('add("error", "xrefs"', 'add("warn", "xrefs"')
            self.assertNotEqual(weakened, source)
            checker.write_text(weakened, encoding="utf-8")
            results = self.results_by_id(acceptance.check_behaviors(component, root / "work"))
            self.assertEqual(results["behavior.valid_fixture"]["status"], acceptance.PASS)
            self.assertEqual(results["behavior.broken_xrefs"]["status"], acceptance.FAIL)
            self.assertFalse(results["behavior.broken_xrefs"]["details"]["matching_issues"])

    def test_unavailable_historical_evidence_is_not_verified(self):
        with tempfile.TemporaryDirectory(prefix="acceptance-self-test-") as temporary:
            component = self.copy_component(Path(temporary))
            shutil.rmtree(component / "scripts")
            shutil.rmtree(component / "references")
            prompt_artifact = component.parent.parent / "prompts" / "project-docs-manager" / "PROMPT.md"
            if prompt_artifact.exists():
                prompt_artifact.unlink()
            prompt_builder = component.parent.parent / "prompts" / "project-docs-manager" / "scripts" / "build_all_in_one.py"
            if prompt_builder.exists():
                prompt_builder.unlink()
            for artifact in component.glob("*.ALL-IN-ONE.md"):
                artifact.unlink()
            (component / "component.json").unlink()
            (component / "SKILL.md").write_text(
                "---\nname: project-docs-manager\ndescription: Minimal historical fixture.\n---\n\n"
                "# Historical fixture\n\nNo scripts or local references existed at this stage.\n",
                encoding="utf-8")
            report = acceptance.run_acceptance(component)
            results = self.results_by_id(report["checks"])
            self.assertEqual(report["status"], acceptance.NOT_VERIFIED)
            self.assertFalse(report["release_eligible"])
            self.assertEqual(report["summary"][acceptance.FAIL], 0)
            self.assertEqual(results["component.unit_tests"]["status"], acceptance.NOT_VERIFIED)
            self.assertEqual(results["all_in_one.consistency"]["status"], acceptance.NOT_VERIFIED)
            self.assertEqual(results["behavior.valid_fixture"]["status"], acceptance.NOT_VERIFIED)
            self.assertEqual(results["behavior.secrets"]["status"], acceptance.NOT_VERIFIED)


if __name__ == "__main__":
    unittest.main()
