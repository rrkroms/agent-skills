#!/usr/bin/env python3
"""Tests for the release-integration planner and its pure guards."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import release_integration  # noqa: E402


class ReleaseIntegrationPlannerTest(unittest.TestCase):
    def test_component_version_is_parsed_from_manifest(self):
        self.assertEqual(
            "0.4.0",
            release_integration.parse_component_version('{"version": "0.4.0"}'),
        )

    def test_component_version_rejects_invalid_manifests(self):
        with self.assertRaises(release_integration.IntegrationError):
            release_integration.parse_component_version("{not json")
        with self.assertRaises(release_integration.IntegrationError):
            release_integration.parse_component_version('{"id": "x"}')

    def test_staged_paths_must_stay_inside_component(self):
        release_integration.assert_component_only(
            ["skills/demo/SKILL.md", "skills/demo/scripts/x.py"], "skills/demo"
        )
        with self.assertRaises(release_integration.IntegrationError):
            release_integration.assert_component_only(
                ["skills/demo/SKILL.md", "scripts/other.py"], "skills/demo"
            )
        with self.assertRaises(release_integration.IntegrationError):
            release_integration.assert_component_only([], "skills/demo")

    def test_plan_lists_merge_catalog_and_test_steps(self):
        plan = release_integration.build_plan(
            "skills/demo", "demo-main", "origin/master",
            "integration/demo-v1.2.3", push=False, open_pr=False,
        )
        self.assertIn("git merge --no-ff --no-commit -s ours demo-main", plan)
        self.assertIn(
            "git restore --source=demo-main --staged --worktree -- skills/demo", plan
        )
        self.assertIn("python scripts/validate_components.py --write-catalog", plan)
        self.assertNotIn("git push -u origin integration/demo-v1.2.3", plan)
        full = release_integration.build_plan(
            "skills/demo", "demo-main", "origin/master",
            "integration/demo-v1.2.3", push=True, open_pr=True,
        )
        self.assertIn("git push -u origin integration/demo-v1.2.3", full)
        self.assertIn("gh pr create (release PR; merge/tag/release still need approval)", full)


if __name__ == "__main__":
    unittest.main()
