#!/usr/bin/env python3
"""Contract tests for extension routing in the project-docs-manager skill."""

import json
from pathlib import Path
import re
import unittest

COMPONENT = Path(__file__).resolve().parent.parent
SKILL_MD = COMPONENT / "SKILL.md"
README_MD = COMPONENT / "README.md"
CATALOG = COMPONENT / "extensions" / "index.json"
MODES_MD = COMPONENT / "references" / "modes.md"
VERIFICATION_MD = COMPONENT / "references" / "verification.md"


def read_text(path):
    return path.read_text(encoding="utf-8").replace("\r\n", "\n").replace("\r", "\n")


def load_catalog():
    return json.loads(read_text(CATALOG))


def section(text, heading):
    """Return the body of the level-2 section with the exact *heading* text."""
    lines = text.split("\n")
    target = "## " + heading
    start = None
    for index, line in enumerate(lines):
        if line.strip() == target:
            start = index + 1
            break
    if start is None:
        return ""
    in_fence = False
    body = []
    for line in lines[start:]:
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
        if not in_fence and line.startswith("## "):
            break
        body.append(line)
    return "\n".join(body)


def ground_rule(text, number):
    """Return the full text of numbered ground rule *number*, with continuations."""
    pattern = r"^%d\. .*(?:\n(?:\s{2,}\S).*)*" % number
    match = re.search(pattern, text, re.MULTILINE)
    return match.group(0) if match else ""


class ExtensionRoutingContractTest(unittest.TestCase):
    def setUp(self):
        self.skill = read_text(SKILL_MD)
        self.readme = read_text(README_MD)
        self.catalog = load_catalog()
        self.modes = read_text(MODES_MD)
        self.verification = read_text(VERIFICATION_MD)

    def test_step_0_0_runs_before_step_0(self):
        routing = self.skill.find("## Step 0.0 - Route extensions")
        setup = self.skill.find("## Step 0 - Setup")
        self.assertNotEqual(-1, routing, "Step 0.0 heading is missing from SKILL.md")
        self.assertNotEqual(-1, setup, "Step 0 heading is missing from SKILL.md")
        self.assertLess(routing, setup, "Step 0.0 must appear before Step 0")

    def test_rule_11_still_routes_extensions(self):
        rule = ground_rule(self.skill, 11)
        self.assertNotEqual("", rule, "ground rule 11 is missing from SKILL.md")
        self.assertIn("Step 0.0", rule, "ground rule 11 must keep the Step 0.0 exception")
        self.assertIn("A small edit can match an extension", rule)

    def test_extensions_section_is_catalog_first(self):
        extensions = section(self.skill, "Extensions")
        self.assertNotEqual("", extensions, "Extensions section is missing from SKILL.md")
        self.assertIn("Discovery starts at the catalog", extensions)
        self.assertNotIn("To use an extension, read the lock", self.skill)

    def test_fast_path_has_five_conditions_and_extension_condition(self):
        self.assertIn("only when all five are true", self.skill)
        self.assertIn("only when all five are true", self.modes)
        self.assertNotIn("all four", self.skill)
        self.assertNotIn("all four", self.modes)
        self.assertNotIn("four safety conditions", self.skill)

        start = self.skill.index("**Fast path.**")
        end = self.skill.index("## Step 5", start)
        conditions = re.findall(r"^([1-9])\. (.+)$", self.skill[start:end], re.MULTILINE)
        self.assertEqual(["1", "2", "3", "4", "5"],
                         [number for number, _ in conditions[:5]])
        self.assertIn("extension", conditions[4][1].lower())

        modes_fast = section(self.modes, "2. Fast path")
        self.assertIn("5. No matching extension is uninstalled", modes_fast)

    def test_catalog_entries_have_unique_ids_and_triggers(self):
        self.assertEqual(1, self.catalog.get("schema"))
        entries = self.catalog.get("extensions")
        self.assertIsInstance(entries, list)
        self.assertTrue(entries, "the extension catalog is empty")
        ids = [entry.get("id") for entry in entries]
        self.assertEqual(len(ids), len(set(ids)), "extension ids must be unique")
        for entry in entries:
            with self.subTest(entry=entry.get("id")):
                triggers = entry.get("triggers")
                self.assertIsInstance(triggers, list)
                self.assertTrue(triggers, "triggers must be a non-empty list")
                for trigger in triggers:
                    self.assertIsInstance(trigger, str)
                    self.assertTrue(trigger.strip(), "triggers must be non-empty strings")
                when_not = entry.get("when_not_to_use")
                if when_not is not None:
                    self.assertIsInstance(when_not, list)
                    for item in when_not:
                        self.assertIsInstance(item, str)
                        self.assertTrue(item.strip())

    def test_readme_documents_routing(self):
        self.assertIn("routes every task through the extension catalog", self.readme)
        self.assertIn("offered, not silently skipped", self.readme)
        self.assertNotIn("To use one, check the lock", self.readme)

    def test_offline_rule_names_exclusive_source(self):
        extensions = section(self.skill, "Extensions")
        self.assertIn(
            "If the user is offline or the fetch fails, say so, record it, and "
            "continue without the extension",
            extensions,
        )
        self.assertIn("Do not go looking for the files anywhere else", extensions)
        self.assertIn(
            "the catalog `source` is the only place this skill fetches from",
            extensions,
        )
        # The Step 0.0 install path names the catalog source explicitly.
        self.assertIn(
            "fetch every file from the catalog `source` at the pinned ref",
            self.skill,
        )

    def test_final_report_requires_extension_line(self):
        self.assertIn("### Extensions", self.verification)
        self.assertIn("None matched", self.verification)
        self.assertIn("mandatory in every final report", self.verification)

    def test_no_extension_id_is_hardcoded_in_skill(self):
        for entry in self.catalog["extensions"]:
            extension_id = entry["id"]
            with self.subTest(extension_id=extension_id):
                self.assertNotIn(extension_id, self.skill)

    def test_plan_records_extension_decision(self):
        plan_section = section(self.modes, "4. Plan file and resume")
        self.assertIn("Extensions:", plan_section)
        self.assertIn("A resumed run keeps that decision instead of re-offering.",
                      plan_section)

    def test_autonomous_mode_does_not_preapprove_install(self):
        self.assertIn("Autonomous mode does not pre-approve extension installation",
                      self.modes)

    def test_description_includes_extension_covered_tasks(self):
        parts = self.skill.split("---", 2)
        self.assertEqual(3, len(parts), "SKILL.md must have YAML frontmatter")
        description = " ".join(parts[1].split("description:", 1)[1].split()).lower()
        self.assertIn("extension", description)
        self.assertIn("commit messages", description)
        self.assertIn("version bumps", description)


class GateTextContractTest(unittest.TestCase):
    def test_block6_reports_alias_skips(self):
        text = read_text(SKILL_MD)
        self.assertIn("already exist under other filenames and will be skipped as aliases", text)
        self.assertIn("name them if you want them created", text)


if __name__ == "__main__":
    unittest.main()
