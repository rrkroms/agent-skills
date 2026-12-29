#!/usr/bin/env python3
"""Tests for the layout check in check_docs.py.

Run from the skill folder:
    python -m unittest discover -s scripts -p "test_*.py"
"""

import contextlib
import io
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

    def index_issues(self, plan=None):
        _, issues, _, _, _ = self.scan(plan)
        return [issue for issue in issues if issue["check"] == "index"]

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

    def test_plan_rejects_placeholder_stack(self):
        for value in ("", "none", "none found", "none found.", "None Found",
                      "undecided", "unknown", "n/a"):
            with self.subTest(value=value):
                plan = self.write("docs/_PLAN.md", PLAN + "stack: %s\n" % value)
                issues = self.plan_issues(plan)
                self.assertEqual(len(issues), 1)
                self.assertEqual(issues[0]["level"], "error")
                self.assertIn("stack: UNKNOWN", issues[0]["message"])

    def test_plan_accepts_unknown_stack(self):
        plan = self.write(
            "docs/_PLAN.md",
            PLAN + "stack: UNKNOWN — evidence: no manifest or existing doc names a stack\n",
        )
        self.assertEqual(self.plan_issues(plan), [])

    def test_summary_reports_missing_plan_metadata(self):
        plan = self.write("docs/_PLAN.md",
                          "# Docs plan\nApproved: test\nRoot exceptions: none\n")
        found, issues, _, _, _ = self.scan(plan)
        self.assertEqual(check_docs.summarize(found, issues)["Plan metadata"], "missing")

    def test_summary_reports_invalid_plan_metadata(self):
        plan = self.write("docs/_PLAN.md", PLAN + "stack: none found\n")
        found, issues, _, _, _ = self.scan(plan)
        self.assertEqual(check_docs.summarize(found, issues)["Plan metadata"], "invalid")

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

    def test_index_errors_for_unlisted_pre_existing_doc(self):
        self.write("adr/0001-decision.md", "# Decision\n")
        self.write("docs/00_DOCS_INDEX.md", "# Index\n\nManaged docs only.\n")
        plan = self.write(
            "docs/_PLAN.md",
            PLAN + "existing_docs: adr/0001-decision.md — evidence: adr/0001-decision.md:1\n",
        )
        issues = [issue for issue in self.index_issues(plan)
                  if "pre-existing" in issue["message"]]
        self.assertEqual(len(issues), 1)
        self.assertEqual(issues[0]["level"], "error")
        self.assertIn("0001-decision.md", issues[0]["message"])

    def test_index_accepts_lowercase_alias(self):
        self.write("docs/glossary.md", "# Glossary\n")
        self.write("docs/00_DOCS_INDEX.md", "# Index\n\n[Glossary](glossary.md)\n")
        plan = self.write("docs/_PLAN.md", PLAN + "GLOSSARY.md -> glossary.md\n")
        self.assertEqual(self.index_issues(plan), [])

    def test_index_accepts_listed_pre_existing_doc(self):
        self.write("adr/0001-decision.md", "# Decision\n")
        self.write("docs/00_DOCS_INDEX.md", "# Index\n\n[Decision](../adr/0001-decision.md)\n")
        plan = self.write(
            "docs/_PLAN.md",
            PLAN + "existing_docs: adr/0001-decision.md — evidence: adr/0001-decision.md:1\n",
        )
        issues = [issue for issue in self.index_issues(plan)
                  if "pre-existing" in issue["message"]]
        self.assertEqual(issues, [])

    def test_index_does_not_flag_a_scanned_doc_twice(self):
        self.write("docs/GLOSSARY.md", "# Glossary\n")
        self.write("docs/00_DOCS_INDEX.md", "# Index\n")
        plan = self.write(
            "docs/_PLAN.md",
            PLAN + "existing_docs: docs/GLOSSARY.md — evidence: docs/GLOSSARY.md\n",
        )
        issues = [issue for issue in self.index_issues(plan)
                  if "pre-existing" in issue["message"]]
        self.assertEqual(issues, [])

    def test_index_ignores_missing_pre_existing_doc(self):
        self.write("docs/00_DOCS_INDEX.md", "# Index\n")
        plan = self.write(
            "docs/_PLAN.md",
            PLAN + "existing_docs: adr/missing.md — evidence: adr/missing.md\n",
        )
        issues = [issue for issue in self.index_issues(plan)
                  if "pre-existing" in issue["message"]]
        self.assertEqual(issues, [])

    def test_docs_readme_does_not_shadow_root_readme(self):
        header = "> Type: Explanation · Status: implemented · Verified against: 0.4.1"
        self.write("README.md", "\n".join([
            header, "", "# Demo", "", "## Overview", "x", "## Features", "x",
            "## Quick start", "x", "## Documentation", "x", "## Open items", "x"]) + "\n")
        self.write("docs/README.md", "# Docs index\n\n- [Glossary](GLOSSARY.md)\n")
        found, issues, _, _, _ = self.scan()
        self.assertEqual((self.root / "README.md").resolve(), found["README.md"].resolve())
        readme_errors = [i for i in issues if i["level"] == "error" and i["file"] == "README.md"]
        self.assertEqual([], readme_errors)

    def test_hyphenated_names_resolve_and_are_not_flagged(self):
        header = "> Type: Explanation · Status: implemented · Verified against: 0.4.1"
        self.write("docs/ARCHITECTURE.md",
                   header + "\n\n# Architecture\n\nSee [Getting started](GETTING-STARTED.md).\n")
        self.write("docs/GETTING-STARTED.md", "# Getting started\n\nSteps here.\n")
        plan = self.root / "docs" / "_PLAN.md"
        plan.write_text(
            "Approved: test\nDocs folder: docs\nRoot exceptions: none\n"
            "GLOSSARY.md -> GETTING-STARTED.md\n", encoding="utf-8")
        found, issues, _, _, _ = self.scan(plan=plan)
        broken = [i for i in issues if i["check"] == "xrefs" and "STARTED.md" in i["message"]]
        self.assertEqual([], broken)
        naming = [i for i in issues if i["check"] == "naming" and i["file"] == "GETTING-STARTED.md"]
        self.assertEqual([], naming)

    def test_glossary_dash_run_cells_are_ignored(self):
        header = "> Type: Reference · Status: implemented · Verified against: 0.4.1"
        self.write("docs/GLOSSARY.md", "\n".join([
            header, "", "# Glossary", "", "| Term | Definition | Avoid |", "|---|---|---|",
            "| `provider` | supplies capability | --- |", "| `adapter` | wraps a provider | – |"]) + "\n")
        self.write("README.md", header + "\n\n# Demo\n\n## Overview\n\nx\n\n---\n\n## Open items\n\nx\n")
        _found, issues, _, _, _ = self.scan()
        avoid = [i for i in issues if i["check"] == "terminology" and "Avoid list" in i["message"]]
        self.assertEqual([], avoid)

    def test_outside_scope_errors_are_labeled_and_counted(self):
        self.write("docs/GLOSSARY.md", "body\n")
        self.write("ARCHITECTURE.md", "body\n" * 10)
        plan = self.write(
            "docs/_PLAN.md",
            PLAN + "| 1 | ARCHITECTURE.md | Explanation | Update | done |\n",
        )
        found, issues, _, _, _ = self.scan(plan)
        outside = [issue for issue in issues if issue.get("scope") == "outside"]
        self.assertEqual({issue["file"] for issue in outside}, {"GLOSSARY.md"})
        self.assertTrue(all(issue["check"] in ("header", "sections")
                            for issue in outside))
        self.assertGreaterEqual(len(outside), 2)
        self.assertEqual(check_docs.summarize(found, issues)["Scope conflicts"],
                         len(outside))

    def test_outside_scope_errors_still_fail_the_run(self):
        self.write("docs/GLOSSARY.md", "body\n")
        self.write("ARCHITECTURE.md", "body\n" * 10)
        plan = self.write(
            "docs/_PLAN.md",
            PLAN + "| 1 | ARCHITECTURE.md | Explanation | Update | done |\n",
        )
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = check_docs.main([
                "--docs", str(self.docs), "--root", str(self.root),
                "--plan", str(plan), "--catalog", str(self.catalog),
            ])
        text = output.getvalue()
        self.assertEqual(code, 1)
        self.assertIn("Scope conflicts: 2", text)
        self.assertIn("Outside approved scope (2)", text)
        self.assertIn("Overall status: FAIL", text)


CATEGORIZED_CATALOG = """\
| # | File | Type | Batch | Category | Recommended when | Owns; does NOT own |
|---|------|------|-------|----------|------------------|--------------------|
| 1 | GLOSSARY.md | Reference | 1 | foundation | Always | Owns: terms |
| 2 | PROJECT_SPEC.md | Explanation | 1 | foundation | Always | Owns: goals |
| 3 | API_SPEC.md | Reference | 3 | api | Always | Owns: endpoints |
| 4 | ARCHITECTURE.md | Explanation | 2 | architecture | Always | Owns: design |
| 5 | 00_DOCS_INDEX.md | Reference | 10 | index | Always | Owns: index |
| 6 | README.md | Explanation | 9 | root | Always | Owns: overview |
"""


class CategorizedLayoutTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.docs = self.root / "docs"
        self.docs.mkdir()
        self.catalog = self.root / "catalog.md"
        self.catalog.write_text(CATEGORIZED_CATALOG, encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, relative, text=None):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text if text is not None else "body\n" * 12, encoding="utf-8")
        return path

    def plan(self, rows, layout="categorized"):
        return self.write(
            "docs/_PLAN.md",
            PLAN + "layout: %s - evidence: test\n" % layout + "".join(rows),
        )

    def issues(self, plan, *checks):
        args = SimpleNamespace(docs=str(self.docs), root=str(self.root),
                               plan=str(plan), catalog=str(self.catalog), expect=[])
        _, issues, _, _, _ = check_docs.scan(args)
        return [issue for issue in issues if issue["check"] in checks]

    def test_categorized_create_targets_pass(self):
        self.write("docs/api/API_SPEC.md")
        self.write("docs/foundation/GLOSSARY.md")
        self.write("docs/00_DOCS_INDEX.md")
        plan = self.plan([
            "| 1 | API_SPEC.md | Reference | Create | done | docs/api/API_SPEC.md |\n",
            "| 2 | GLOSSARY.md | Reference | Create | done | docs/foundation/GLOSSARY.md |\n",
            "| 3 | 00_DOCS_INDEX.md | Reference | Create | done | docs/00_DOCS_INDEX.md |\n",
        ])
        self.assertEqual(self.issues(plan, "layout", "plan"), [])

    def test_create_target_must_use_the_category_folder(self):
        self.write("docs/API_SPEC.md")
        plan = self.plan([
            "| 1 | API_SPEC.md | Reference | Create | done | docs/API_SPEC.md |\n"])
        issues = self.issues(plan, "layout")
        self.assertEqual(len(issues), 1)
        self.assertIn("expected docs/api/API_SPEC.md", issues[0]["message"])

    def test_missing_target_file_fails(self):
        plan = self.plan([
            "| 1 | API_SPEC.md | Reference | Create | done | docs/api/API_SPEC.md |\n"])
        issues = self.issues(plan, "layout")
        self.assertEqual(len(issues), 1)
        self.assertIn("does not exist", issues[0]["message"])

    def test_categorized_plan_without_target_fails(self):
        self.write("docs/api/API_SPEC.md")
        plan = self.plan(["| 1 | API_SPEC.md | Reference | Create | done |\n"])
        issues = self.issues(plan, "plan")
        self.assertTrue(any("has no Target" in issue["message"] for issue in issues))

    def test_unknown_layout_value_fails(self):
        plan = self.plan([], layout="grid")
        issues = self.issues(plan, "plan")
        self.assertTrue(any("use 'flat' or 'categorized'" in issue["message"]
                            for issue in issues))

    def test_invalid_layout_reports_once_without_target_mismatches(self):
        self.write("docs/api/API_SPEC.md")
        plan = self.plan(
            ["| 1 | API_SPEC.md | Reference | Create | done | docs/api/API_SPEC.md |\n"],
            layout="grid")
        self.assertEqual(self.issues(plan, "layout"), [])
        self.assertEqual(len(self.issues(plan, "plan")), 1)

    def test_flat_create_target_must_stay_flat(self):
        self.write("docs/api/API_SPEC.md")
        plan = self.plan(
            ["| 1 | API_SPEC.md | Reference | Create | done | docs/api/API_SPEC.md |\n"],
            layout="flat")
        issues = self.issues(plan, "layout")
        self.assertEqual(len(issues), 1)
        self.assertIn("expected docs/API_SPEC.md", issues[0]["message"])

    def test_update_keeps_an_existing_flat_path_in_a_categorized_run(self):
        self.write("docs/PROJECT_SPEC.md")
        plan = self.plan([
            "| 1 | PROJECT_SPEC.md | Explanation | Update | done | docs/PROJECT_SPEC.md |\n"])
        self.assertEqual(self.issues(plan, "layout", "plan"), [])

    def test_target_outside_the_repository_fails(self):
        plan = self.plan([
            "| 1 | API_SPEC.md | Reference | Create | done | ../API_SPEC.md |\n"])
        issues = self.issues(plan, "layout")
        self.assertTrue(any("inside the repository" in issue["message"] for issue in issues))

    def test_readme_create_target_is_the_repository_root(self):
        self.write("README.md")
        plan = self.plan([
            "| 1 | README.md | Explanation | Create | done | README.md |\n"])
        self.assertEqual(self.issues(plan, "layout", "plan"), [])

    def test_extra_falls_back_to_the_extras_folder(self):
        self.write("docs/extras/HOWTO_ADD_CACHE.md")
        plan = self.plan([
            "| 1 | HOWTO_ADD_CACHE.md | How-to | Create | done | docs/extras/HOWTO_ADD_CACHE.md |\n"])
        self.assertEqual(self.issues(plan, "layout", "plan"), [])

    def test_index_links_resolve_across_category_folders(self):
        self.write("docs/api/API_SPEC.md")
        self.write("docs/00_DOCS_INDEX.md", "# Index\n\n- [API](api/API_SPEC.md)\n")
        self.write("docs/foundation/GLOSSARY.md",
                   "# Glossary\n\nSee [the index](../00_DOCS_INDEX.md).\n")
        plan = self.plan([])
        self.assertEqual(self.issues(plan, "xrefs"), [])


class PlanLayoutParsingTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def parse(self, text):
        plan = self.root / "_PLAN.md"
        plan.write_text(text, encoding="utf-8")
        return check_docs.load_plan(plan)

    def test_flat_plan_targets_are_parsed(self):
        rows, _, meta = self.parse(
            PLAN + "| 1 | GLOSSARY.md | Reference | Create | todo | docs/GLOSSARY.md |\n"
            "| 2 | README.md | Explanation | Update | done | README.md |\n"
            "layout: flat - evidence: default\n",
        )
        self.assertEqual([row["target"] for row in rows],
                         ["docs/GLOSSARY.md", "README.md"])
        self.assertEqual(meta["layout"], "flat")

    def test_categorized_plan_keeps_the_category_folder(self):
        rows, _, meta = self.parse(
            PLAN + "| 1 | API_SPEC.md | Reference | Create | todo | docs/api/API_SPEC.md |\n"
            "| 2 | 00_DOCS_INDEX.md | Reference | Create | todo | docs/00_DOCS_INDEX.md |\n"
            'layout: categorized - evidence: user: "topic folders"\n',
        )
        self.assertEqual(rows[0]["target"], "docs/api/API_SPEC.md")
        self.assertEqual(rows[1]["target"], "docs/00_DOCS_INDEX.md")
        self.assertEqual(meta["layout"], "categorized")

    def test_legacy_plan_without_target_column_still_parses(self):
        rows, _, meta = self.parse(
            PLAN + "| 1 | GLOSSARY.md | Reference | Create | todo |\n")
        self.assertEqual(rows[0]["file"], "GLOSSARY.md")
        self.assertEqual(rows[0]["status"], "todo")
        self.assertIsNone(rows[0]["target"])
        self.assertIsNone(meta["layout"])
        self.assertFalse(meta["has_layout"])

    def test_empty_target_cell_means_no_target(self):
        rows, _, _ = self.parse(
            PLAN + "| 1 | GLOSSARY.md | Reference | Create | todo |  |\n")
        self.assertIsNone(rows[0]["target"])

    def test_target_is_normalized(self):
        rows, _, _ = self.parse(
            PLAN + "| 1 | GLOSSARY.md | Reference | Create | todo | `.\\docs\\GLOSSARY.md` |\n")
        self.assertEqual(rows[0]["target"], "docs/GLOSSARY.md")

    def test_unknown_layout_value_is_kept_for_validation(self):
        _, _, meta = self.parse(PLAN + "layout: grid - evidence: test\n")
        self.assertTrue(meta["has_layout"])
        self.assertEqual(meta["layout"], "grid")


if __name__ == "__main__":
    unittest.main()
