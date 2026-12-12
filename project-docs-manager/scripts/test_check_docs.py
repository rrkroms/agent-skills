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
"""

PLAN = """\
# Docs plan
Approved: test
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


if __name__ == "__main__":
    unittest.main()
