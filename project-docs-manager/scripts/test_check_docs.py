#!/usr/bin/env python3
"""Tests for the layout check in check_docs.py.

Run from the skill folder:
    python -m unittest discover -s scripts -p "test_*.py"
"""

import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_docs  # noqa: E402


CATALOG = """\
| # | File | Type | Batch | Recommended when | Owns; does NOT own |
|---|------|------|-------|------------------|--------------------|
| 1 | GLOSSARY.md | Reference | 1 | Always | Owns: terms |
| 2 | README.md | Explanation | 9 | Always | Owns: overview |
| 3 | AGENTS.md | How-to | 9 | Always | Owns: rules |
| 4 | ARCHITECTURE.md | Explanation | 2 | Always | Owns: design |
| 5 | 00_DOCS_INDEX.md | Reference | 10 | Always | Owns: index |
"""

PLAN = """\
# Docs plan
Approved: test
Docs folder: docs
Root exceptions: ARCHITECTURE.md
"""


class LayoutCheckTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.docs = self.root / "docs"
        self.docs.mkdir()
        self.catalog = self.root / "catalog.md"
        self.catalog.write_text(CATALOG, encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, relative, text="body\n"):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def scan(self, plan=None, docs=None):
        args = SimpleNamespace(docs=str(docs or self.docs), root=str(self.root),
                               plan=str(plan) if plan else None,
                               catalog=str(self.catalog), expect=[])
        return check_docs.scan(args)

    def layout_issues(self, plan=None):
        _, issues, _, _, _ = self.scan(plan)
        return [issue for issue in issues if issue["check"] == "layout"]

    def xref_issues(self, plan=None):
        _, issues, _, _, _ = self.scan(plan)
        return [issue for issue in issues if issue["check"] == "xrefs"]

    def plan_issues(self, plan=None):
        _, issues, _, _, _ = self.scan(plan)
        return [issue for issue in issues if issue["check"] == "plan"]

    def test_flat_docs_pass(self):
        self.write("docs/GLOSSARY.md")
        self.write("README.md")
        self.write("AGENTS.md")
        self.assertEqual(self.layout_issues(), [])

    def test_managed_doc_at_root_fails(self):
        self.write("GLOSSARY.md")
        issues = self.layout_issues()
        self.assertEqual(len(issues), 1)
        self.assertEqual(issues[0]["level"], "error")
        self.assertIn("repository root", issues[0]["message"])

    def test_readme_and_agents_at_root_are_allowed(self):
        self.write("README.md")
        self.write("AGENTS.md")
        self.assertEqual(self.layout_issues(), [])

    def test_unmanaged_doc_at_root_is_ignored(self):
        self.write("NOTES.md")
        self.assertEqual(self.layout_issues(), [])

    def test_root_exception_is_allowed(self):
        self.write("ARCHITECTURE.md")
        plan = self.write("docs/_PLAN.md", PLAN)
        self.assertEqual(self.layout_issues(plan), [])

    def test_done_root_exception_is_collected_and_complete(self):
        architecture = self.write("ARCHITECTURE.md", "body\n" * 10)
        plan = self.write(
            "docs/_PLAN.md",
            PLAN + "| 1 | ARCHITECTURE.md | Explanation | Update | done |\n",
        )
        found, issues, _, _, _ = self.scan(plan)
        self.assertEqual(found.get("ARCHITECTURE.md"), architecture)
        self.assertEqual(
            [issue for issue in issues if issue["check"] == "completeness"], []
        )

    def test_subfolder_under_docs_is_allowed(self):
        self.write("docs/api/GLOSSARY.md")
        self.assertEqual(self.layout_issues(), [])

    def test_docs_folder_at_root_disables_the_check(self):
        self.write("GLOSSARY.md")
        _, issues, _, _, _ = self.scan(docs=self.root)
        self.assertEqual([issue for issue in issues if issue["check"] == "layout"], [])

    def test_summary_counts_layout_violations(self):
        self.write("GLOSSARY.md")
        found, issues, _, _, _ = self.scan()
        self.assertEqual(check_docs.summarize(found, issues)["Layout violations"], 1)

    def test_complete_plan_metadata_passes(self):
        self.write("docs/GLOSSARY.md")
        plan = self.write("docs/_PLAN.md", PLAN)
        self.assertEqual(self.plan_issues(plan), [])

    def test_plan_without_docs_folder_fails(self):
        self.write("docs/GLOSSARY.md")
        plan = self.write("docs/_PLAN.md",
                          "# Docs plan\nApproved: test\nRoot exceptions: none\n")
        issues = self.plan_issues(plan)
        self.assertEqual(len(issues), 1)
        self.assertIn("Docs folder", issues[0]["message"])

    def test_plan_without_root_exceptions_fails(self):
        self.write("docs/GLOSSARY.md")
        plan = self.write("docs/_PLAN.md",
                          "# Docs plan\nApproved: test\nDocs folder: docs\n")
        issues = self.plan_issues(plan)
        self.assertEqual(len(issues), 1)
        self.assertIn("Root exceptions", issues[0]["message"])

    def test_plan_docs_folder_mismatch_fails(self):
        self.write("docs/GLOSSARY.md")
        plan = self.write(
            "docs/_PLAN.md",
            "# Docs plan\nApproved: test\nDocs folder: documentation\nRoot exceptions: none\n",
        )
        issues = self.plan_issues(plan)
        self.assertEqual(len(issues), 1)
        self.assertIn("does not match", issues[0]["message"])

    def test_summary_reports_missing_plan_metadata(self):
        plan = self.write("docs/_PLAN.md",
                          "# Docs plan\nApproved: test\nRoot exceptions: none\n")
        found, issues, _, _, _ = self.scan(plan)
        self.assertEqual(check_docs.summarize(found, issues)["Plan metadata"], "missing")

    def test_relative_link_to_root_readme_passes(self):
        self.write("README.md")
        self.write("docs/00_DOCS_INDEX.md", "# Index\n\n[README](../README.md)\n")
        self.assertEqual(self.xref_issues(), [])

    def test_relative_link_to_sibling_passes(self):
        self.write("docs/GLOSSARY.md")
        self.write("docs/00_DOCS_INDEX.md", "# Index\n\n[Glossary](GLOSSARY.md)\n")
        self.assertEqual(self.xref_issues(), [])

    def test_bare_name_does_not_resolve_from_a_subfolder(self):
        self.write("README.md")
        self.write("docs/00_DOCS_INDEX.md", "# Index\n\n[README](README.md)\n")
        issues = self.xref_issues()
        self.assertEqual(len(issues), 1)
        self.assertIn("broken link", issues[0]["message"])


if __name__ == "__main__":
    unittest.main()
