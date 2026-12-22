from __future__ import annotations

import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

import validate_components as validator  # noqa: E402


class ComponentRepositoryTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary_directory.name).resolve()

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    def write(self, relative: str, content: str) -> Path:
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8", newline="\n")
        return path

    def write_json(self, relative: str, value: object) -> Path:
        return self.write(relative, json.dumps(value, indent=2) + "\n")

    def add_component(
        self,
        component_id: str = "demo",
        *,
        path: str | None = None,
        component_type: str = "skill",
        version: str = "1.2.3",
        entrypoint: str = "SKILL.md",
        extra_fields: dict[str, object] | None = None,
    ) -> Path:
        component_path = path or f"components/{component_id}"
        manifest = {
            "schema": 1,
            "id": component_id,
            "type": component_type,
            "version": version,
            "entrypoint": entrypoint,
        }
        if extra_fields:
            manifest.update(extra_fields)
        self.write_json(f"{component_path}/component.json", manifest)
        try:
            validator.validate_relative_path(entrypoint)
        except validator.ValidationError:
            pass
        else:
            entrypoint_path = self.root / component_path / entrypoint
            entrypoint_path.parent.mkdir(parents=True, exist_ok=True)
            if not entrypoint_path.exists():
                entrypoint_path.write_text("# Demo\n", encoding="utf-8")
        self.write(
            f"{component_path}/CHANGELOG.md",
            f"# Changelog\n\n## {version}\n\n- Initial release.\n",
        )
        return self.root / component_path

    def add_extension_consumer(self, *, with_lock: bool = True) -> dict[str, object]:
        self.add_component(
            "demo-extension",
            path="skill-extensions/demo-extension",
            component_type="extension",
            version="1.0.0",
            entrypoint="EXTENSION.md",
        )
        self.write(
            "skill-extensions/demo-extension/guides/usage.md",
            "# Usage\n\nExamples\n",
        )
        entry: dict[str, object] = {
            "id": "demo-extension",
            "version": "1.0.0",
            "description": "Demonstrate consumer extension validation.",
            "source": "https://example.test/components.git",
            "path": "skill-extensions/demo-extension",
            "ref": "a" * 40,
            "files": ["EXTENSION.md", "guides/usage.md"],
            "triggers": ["demo task", "demo request"],
        }
        self.write_json("consumer/extensions/index.json", {"schema": 1, "extensions": [entry]})
        if with_lock:
            payload_contents = {
                "EXTENSION.md": b"# Demo\r\n",
                "guides/usage.md": b"# Usage\r\n\r\nExamples\r",
            }
            locked_files = {}
            for name, content in payload_contents.items():
                payload = self.root / "consumer/extensions/demo-extension" / name
                payload.parent.mkdir(parents=True, exist_ok=True)
                payload.write_bytes(content)
                normalized = content.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
                locked_files[name] = "sha256:" + hashlib.sha256(normalized).hexdigest()
            self.write_json(
                "consumer/extensions/installed.json",
                {
                    "schema": 1,
                    "installed": {
                        "demo-extension": {
                            "version": "1.0.0",
                            "ref": "a" * 40,
                            "files": locked_files,
                        }
                    },
                },
            )
        return entry

    def add_legacy(
        self,
        component_id: str = "old-prompt",
        *,
        path: str = "legacy-prompts",
        entrypoint: str = "PROMPT.md",
    ) -> None:
        self.write(f"{path}/{entrypoint}", "Legacy prompt\n")
        self.write_json(
            "legacy-components.json",
            {
                "schema": 1,
                "legacy_components": [
                    {
                        "id": component_id,
                        "type": "prompt",
                        "path": path,
                        "entrypoint": entrypoint,
                        "reason": "Pre-existing asset without a reviewed version.",
                    }
                ],
            },
        )

    def run_validator(self, *arguments: str) -> subprocess.CompletedProcess[str]:
        environment = os.environ.copy()
        environment["PYTHONDONTWRITEBYTECODE"] = "1"
        return subprocess.run(
            [
                sys.executable,
                str(SCRIPT_DIR / "validate_components.py"),
                "--repo-root",
                str(self.root),
                *arguments,
            ],
            cwd=self.root,
            env=environment,
            text=True,
            capture_output=True,
            check=False,
        )

    def write_valid_catalog(self) -> dict[str, object]:
        result = validator.validate_repository(self.root)
        self.assertEqual([], result.errors)
        catalog = validator.generate_catalog(result.components, result.legacy)
        validator.write_catalog(self.root, catalog)
        return catalog


class ValidationTests(ComponentRepositoryTestCase):
    def test_valid_components_legacy_warning_and_deterministic_catalog(self) -> None:
        zeta = self.add_component("zeta", component_type="agent", entrypoint="AGENT.md")
        (zeta / "VERSION").write_text("1.2.3\n", encoding="utf-8")
        self.add_component(
            "alpha",
            component_type="extension",
            version="2.0.0-rc.1+build.5",
            entrypoint="EXTENSION.md",
        )
        self.add_legacy()

        written = self.run_validator("--write-catalog")
        self.assertEqual(0, written.returncode, written.stderr)
        self.assertIn("LEGACY warning: prompt/old-prompt", written.stdout)
        self.assertIn("Wrote generated catalog:", written.stdout)
        self.assertIn("SUCCESS: validated 2 component(s) and 1 legacy asset(s)", written.stdout)

        catalog = json.loads((self.root / "catalog.json").read_text(encoding="utf-8"))
        self.assertEqual(["alpha", "zeta"], [item["id"] for item in catalog["components"]])
        self.assertEqual("extension/alpha/v2.0.0-rc.1+build.5", catalog["components"][0]["tag"])
        self.assertEqual("components/alpha", catalog["components"][0]["path"])
        self.assertEqual(["old-prompt"], [item["id"] for item in catalog["legacy"]])
        self.assertEqual(
            validator.serialize_catalog(catalog), (self.root / "catalog.json").read_bytes()
        )

        checked = self.run_validator()
        self.assertEqual(0, checked.returncode, checked.stderr)
        self.assertIn("catalog.json is up to date", checked.stdout)

    def test_malformed_json_and_exact_manifest_fields(self) -> None:
        component = self.add_component()
        manifest = component / "component.json"
        manifest.write_text('{"schema": 1,]', encoding="utf-8")
        result = validator.validate_repository(self.root)
        self.assertTrue(any("malformed JSON" in error for error in result.errors))

        cases = [
            ({"schema": True}, "schema must be the integer 1"),
            ({"unexpected": "value"}, "additional field(s) not allowed"),
            ({"type": "other"}, "type must be one of"),
            ({"id": "Bad_ID"}, "id must contain lowercase"),
        ]
        for replacement, message in cases:
            with self.subTest(message=message):
                data = {
                    "schema": 1,
                    "id": "demo",
                    "type": "skill",
                    "version": "1.2.3",
                    "entrypoint": "SKILL.md",
                }
                data.update(replacement)
                manifest.write_text(json.dumps(data), encoding="utf-8")
                result = validator.validate_repository(self.root)
                self.assertTrue(any(message in error for error in result.errors), result.errors)

        manifest.write_text('{"schema": 1, "schema": 1}', encoding="utf-8")
        result = validator.validate_repository(self.root)
        self.assertTrue(any("duplicate JSON key" in error for error in result.errors))

    def test_semver_prerelease_build_and_invalid_numeric_identifiers(self) -> None:
        valid_versions = [
            "0.0.0",
            "1.0.0-alpha",
            "1.0.0-alpha.1",
            "1.0.0-0.3.7",
            "1.0.0-x-y-z.--",
            "1.0.0+build.1",
            "1.0.0-beta.11+exp.sha.5114f85",
        ]
        invalid_versions = [
            "1.0",
            "v1.0.0",
            "01.0.0",
            "1.01.0",
            "1.0.01",
            "1.0.0-01",
            "1.0.0-alpha..1",
            "1.0.0-",
            "1.0.0+",
            "1.0.0+build..1",
            "１.0.0",
        ]
        for version in valid_versions:
            with self.subTest(valid=version):
                self.assertTrue(validator.is_semver(version))
        for version in invalid_versions:
            with self.subTest(invalid=version):
                self.assertFalse(validator.is_semver(version))

        component = self.add_component()
        for version in invalid_versions[:6]:
            with self.subTest(manifest_version=version):
                data = json.loads((component / "component.json").read_text(encoding="utf-8"))
                data["version"] = version
                (component / "component.json").write_text(json.dumps(data), encoding="utf-8")
                result = validator.validate_repository(self.root)
                self.assertTrue(any("Semantic Versioning 2.0.0" in error for error in result.errors))

    def test_duplicate_component_ids_and_legacy_collision(self) -> None:
        self.add_component("same", path="components/one")
        self.add_component("same", path="components/two")
        result = validator.validate_repository(self.root)
        self.assertTrue(any("duplicate component id 'same'" in error for error in result.errors))

        self.add_legacy("same", path="legacy")
        result = validator.validate_repository(self.root)
        self.assertTrue(
            any("both a component and a legacy record" in error for error in result.errors)
        )

    def test_missing_escaping_and_non_file_entrypoints(self) -> None:
        component = self.add_component()
        self.write("outside.md", "Outside the component\n")
        manifest = component / "component.json"
        original = json.loads(manifest.read_text(encoding="utf-8"))
        for entrypoint in ("MISSING.md", "../outside.md", "nested/../../outside.md", "/etc/passwd"):
            with self.subTest(entrypoint=entrypoint):
                data = dict(original, entrypoint=entrypoint)
                manifest.write_text(json.dumps(data), encoding="utf-8")
                result = validator.validate_repository(self.root)
                self.assertTrue(result.errors)
                self.assertTrue(any("entrypoint" in error for error in result.errors))

        (component / "directory-entrypoint").mkdir()
        manifest.write_text(
            json.dumps(dict(original, entrypoint="directory-entrypoint")), encoding="utf-8"
        )
        result = validator.validate_repository(self.root)
        self.assertTrue(any("not a regular file" in error for error in result.errors))

    def test_version_file_mismatch(self) -> None:
        component = self.add_component(version="1.2.3")
        (component / "VERSION").write_text("1.2.4\n", encoding="utf-8")
        result = validator.validate_repository(self.root)
        self.assertTrue(any("VERSION value '1.2.4'" in error for error in result.errors))

    def test_missing_or_non_file_changelog_fails_validation(self) -> None:
        component = self.add_component()
        changelog = component / "CHANGELOG.md"
        changelog.unlink()
        result = validator.validate_repository(self.root)
        self.assertTrue(any("CHANGELOG.md is missing or unsafe" in error for error in result.errors))

        changelog.mkdir()
        result = validator.validate_repository(self.root)
        self.assertTrue(any("is not a regular file" in error for error in result.errors))

    def test_changelog_requires_exact_manifest_version_heading(self) -> None:
        self.add_component(version="1.2.3")
        for content in (
            "# Changelog\n\n## 1.2.4\n\n- Wrong version.\n",
            "# Changelog\n\n## 1.2.3 - dated\n\n- Not an exact heading.\n",
            "# Changelog\n\n### 1.2.3\n\n- Not a level-two heading.\n",
        ):
            with self.subTest(content=content):
                self.write("components/demo/CHANGELOG.md", content)
                result = validator.validate_repository(self.root)
                self.assertTrue(
                    any("no exact '## 1.2.3' section" in error for error in result.errors),
                    result.errors,
                )

    def test_changelog_accepts_release_heading_semantics(self) -> None:
        self.add_component(version="1.2.3")
        self.write(
            "components/demo/CHANGELOG.md",
            "# Changelog\n\n  ## 1.2.3 \t\n\n- Current release.\n\n### Details\n",
        )
        result = validator.validate_repository(self.root)
        self.assertEqual([], result.errors)

    def test_legacy_errors_are_not_silently_ignored(self) -> None:
        self.add_component()
        self.write_json(
            "legacy-components.json",
            {
                "schema": 1,
                "legacy_components": [
                    {
                        "id": "missing-legacy",
                        "type": "prompt",
                        "path": "does-not-exist",
                        "entrypoint": "PROMPT.md",
                        "reason": "Pre-existing asset.",
                    }
                ],
            },
        )
        result = validator.validate_repository(self.root)
        self.assertTrue(any("path does not exist" in error for error in result.errors))

        component_path = self.root / "components/demo"
        self.write_json(
            "legacy-components.json",
            {
                "schema": 1,
                "legacy_components": [
                    {
                        "id": "different-id",
                        "type": "skill",
                        "path": "components/demo",
                        "entrypoint": "SKILL.md",
                        "reason": "Incorrectly migrated but still listed.",
                    }
                ],
            },
        )
        self.assertTrue(component_path.joinpath("component.json").exists())
        result = validator.validate_repository(self.root)
        self.assertTrue(
            any("must not also contain component.json" in error for error in result.errors)
        )

    def test_unregistered_conventional_assets_are_reported(self) -> None:
        assets = (
            "unregistered-skill/SKILL.md",
            "skills/unregistered-skill/SKILL.md",
            "skill-extensions/unregistered-extension/EXTENSION.md",
            "agents/unregistered-agent/AGENT.md",
            "prompts/unregistered-flat.md",
            "prompts/unregistered-directory/PROMPT.md",
        )
        for asset in assets:
            self.write(asset, "# Unregistered\n")

        result = validator.validate_repository(self.root)

        self.assertEqual(len(assets), len(result.errors), result.errors)
        for asset in assets:
            with self.subTest(asset=asset):
                self.assertTrue(
                    any(
                        f"unregistered asset {asset!r}" in error
                        for error in result.errors
                    ),
                    result.errors,
                )

    def test_conventional_assets_accept_exact_component_and_legacy_coverage(self) -> None:
        self.add_component("covered-skill", path="covered-skill")
        self.add_component(
            "covered-extension",
            path="skill-extensions/covered-extension",
            component_type="extension",
            entrypoint="EXTENSION.md",
        )
        self.add_component(
            "covered-agent",
            path="agents/covered-agent",
            component_type="agent",
            entrypoint="AGENT.md",
        )
        self.add_component(
            "covered-prompt",
            path="prompts/covered-prompt",
            component_type="prompt",
            entrypoint="PROMPT.md",
        )
        self.write("prompts/covered-prompt/REFERENCE.md", "Supporting documentation\n")
        legacy_records = []
        for component_id, entrypoint in (
            ("first-legacy-prompt", "FIRST.md"),
            ("second-legacy-prompt", "SECOND.md"),
        ):
            self.write(f"prompts/{entrypoint}", "Legacy prompt\n")
            legacy_records.append(
                {
                    "id": component_id,
                    "type": "prompt",
                    "path": "prompts",
                    "entrypoint": entrypoint,
                    "reason": "Pre-existing asset without a reviewed version.",
                }
            )
        self.write_json(
            "legacy-components.json",
            {"schema": 1, "legacy_components": legacy_records},
        )

        result = validator.validate_repository(self.root)

        self.assertEqual([], result.errors)
        self.assertEqual(4, len(result.components))
        self.assertEqual(2, len(result.legacy))

    def test_invalid_manifest_does_not_add_unregistered_asset_error(self) -> None:
        component = self.add_component("broken-skill", path="broken-skill")
        (component / "component.json").write_text('{"schema": 1,]', encoding="utf-8")

        result = validator.validate_repository(self.root)

        self.assertEqual(1, len(result.errors), result.errors)
        self.assertIn("malformed JSON", result.errors[0])
        self.assertNotIn("unregistered asset", result.errors[0])

    def test_consumer_extension_catalog_and_lf_normalized_lock_are_valid(self) -> None:
        self.add_extension_consumer()
        result = validator.validate_repository(self.root)
        self.assertEqual([], result.errors)

        self.write_json("consumer/extensions/installed.json", {"schema": 1, "installed": {}})
        result = validator.validate_repository(self.root)
        self.assertEqual([], result.errors)

        (self.root / "consumer/extensions/installed.json").unlink()
        result = validator.validate_repository(self.root)
        self.assertEqual([], result.errors)

    def test_consumer_extension_accepts_optional_task_routing_metadata(self) -> None:
        entry = self.add_extension_consumer(with_lock=False)
        routed = copy.deepcopy(entry)
        routed["when_not_to_use"] = ["unrelated demo work"]
        self.write_json(
            "consumer/extensions/index.json", {"schema": 1, "extensions": [routed]}
        )
        result = validator.validate_repository(self.root)
        self.assertEqual([], result.errors)

        # An empty when_not_to_use list is allowed; an empty triggers list is
        # not (an extension that can never match is a configuration error).
        routed = copy.deepcopy(entry)
        routed["when_not_to_use"] = []
        self.write_json(
            "consumer/extensions/index.json", {"schema": 1, "extensions": [routed]}
        )
        result = validator.validate_repository(self.root)
        self.assertEqual([], result.errors)

        # Omitting both optional fields stays valid for older catalogs.
        self.write_json(
            "consumer/extensions/index.json", {"schema": 1, "extensions": [entry]}
        )
        result = validator.validate_repository(self.root)
        self.assertEqual([], result.errors)

    def test_consumer_extension_rejects_duplicate_ids_and_invalid_metadata(self) -> None:
        entry = self.add_extension_consumer(with_lock=False)
        cases = [
            ({"ref": "A" * 40}, "ref must be exactly 40 lowercase"),
            ({"version": "v1.0.0"}, "Semantic Versioning 2.0.0"),
            ({"path": "../outside"}, "unsafe component path"),
            ({"source": "http://example.test/components.git"}, "source must be an HTTPS URL"),
            ({"description": "  "}, "description must be a non-empty string"),
            ({"files": []}, "files must be a non-empty array"),
            ({"files": ["EXTENSION.md", "payload.txt"]}, "Markdown (.md) file"),
            ({"unexpected": True}, "additional field(s) not allowed"),
            ({"triggers": []}, "triggers must be a non-empty array"),
            ({"triggers": "demo task"}, "triggers must be a non-empty array"),
            ({"triggers": [42]}, "triggers[0]: must be a non-empty string"),
            ({"triggers": ["", "  "]}, "triggers[0]: must be a non-empty string"),
            ({"triggers": ["demo task", "demo task"]}, "duplicate phrase 'demo task'"),
            ({"when_not_to_use": [42]}, "when_not_to_use[0]: must be a non-empty string"),
        ]
        for overrides, message in cases:
            with self.subTest(overrides=overrides):
                changed = copy.deepcopy(entry)
                changed.update(overrides)
                self.write_json(
                    "consumer/extensions/index.json", {"schema": 1, "extensions": [changed]}
                )
                result = validator.validate_repository(self.root)
                self.assertTrue(any(message in error for error in result.errors), result.errors)

        self.write_json(
            "consumer/extensions/index.json", {"schema": 1, "extensions": [entry, entry]}
        )
        result = validator.validate_repository(self.root)
        self.assertTrue(any("duplicate extension id 'demo-extension'" in error for error in result.errors))

    def test_consumer_extension_cross_checks_root_component(self) -> None:
        entry = self.add_extension_consumer(with_lock=False)
        cases = [
            ({"id": "missing-extension"}, "found 0"),
            ({"version": "2.0.0"}, "version does not match the root component"),
            ({"path": "skill-extensions/other"}, "path does not match the root component"),
            ({"files": ["guides/usage.md"]}, "files must include root component entrypoint"),
        ]
        for overrides, message in cases:
            with self.subTest(overrides=overrides):
                changed = copy.deepcopy(entry)
                changed.update(overrides)
                self.write_json(
                    "consumer/extensions/index.json", {"schema": 1, "extensions": [changed]}
                )
                result = validator.validate_repository(self.root)
                self.assertTrue(any(message in error for error in result.errors), result.errors)

        self.write_json("consumer/extensions/index.json", {"schema": 1, "extensions": [entry]})
        manifest_path = self.root / "skill-extensions/demo-extension/component.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["type"] = "skill"
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        result = validator.validate_repository(self.root)
        self.assertTrue(any("must have type 'extension'" in error for error in result.errors))

    def test_installed_lock_rejects_mismatches_and_unsafe_names(self) -> None:
        self.add_extension_consumer()
        lock_path = self.root / "consumer/extensions/installed.json"
        original = json.loads(lock_path.read_text(encoding="utf-8"))
        cases: list[tuple[dict[str, object], str]] = []

        changed = copy.deepcopy(original)
        changed["installed"]["demo-extension"]["version"] = "2.0.0"
        cases.append((changed, "version does not match the index entry"))
        changed = copy.deepcopy(original)
        changed["installed"]["demo-extension"]["ref"] = "b" * 40
        cases.append((changed, "ref does not match the index entry"))
        changed = copy.deepcopy(original)
        del changed["installed"]["demo-extension"]["files"]["guides/usage.md"]
        cases.append((changed, "files must exactly match index runtime files"))
        changed = copy.deepcopy(original)
        changed["installed"]["demo-extension"]["files"]["EXTENSION.md"] = "sha256:" + "A" * 64
        cases.append((changed, "64 lowercase"))
        changed = copy.deepcopy(original)
        changed["installed"]["unknown"] = changed["installed"].pop("demo-extension")
        cases.append((changed, "id does not exist"))
        changed = copy.deepcopy(original)
        changed["installed"]["demo-extension"]["files"]["../outside.md"] = "sha256:" + "0" * 64
        cases.append((changed, "unsafe installed payload path"))

        for lock, message in cases:
            with self.subTest(message=message):
                self.write_json("consumer/extensions/installed.json", lock)
                result = validator.validate_repository(self.root)
                self.assertTrue(any(message in error for error in result.errors), result.errors)

    def test_installed_lock_rejects_hash_drift_and_missing_payload(self) -> None:
        self.add_extension_consumer()
        usage = self.root / "consumer/extensions/demo-extension/guides/usage.md"
        usage.write_bytes(b"drift\n")
        result = validator.validate_repository(self.root)
        self.assertTrue(any("SHA-256 drift" in error for error in result.errors), result.errors)

        usage.write_bytes(b"# Usage\r\n\r\nExamples\r")
        entrypoint = self.root / "consumer/extensions/demo-extension/EXTENSION.md"
        entrypoint.unlink()
        result = validator.validate_repository(self.root)
        self.assertTrue(any("is missing or unsafe" in error for error in result.errors), result.errors)

    def test_catalog_drift_and_regeneration(self) -> None:
        self.add_component()
        catalog = self.write_valid_catalog()
        catalog_path = self.root / "catalog.json"
        catalog_path.write_bytes(catalog_path.read_bytes() + b"\n")
        drifted = self.run_validator()
        self.assertNotEqual(0, drifted.returncode)
        self.assertIn("does not exactly match generated content", drifted.stderr)

        regenerated = self.run_validator("--write-catalog")
        self.assertEqual(0, regenerated.returncode, regenerated.stderr)
        self.assertEqual(validator.serialize_catalog(catalog), catalog_path.read_bytes())

        component_manifest = self.root / "components/demo/component.json"
        data = json.loads(component_manifest.read_text(encoding="utf-8"))
        data["version"] = "2.0.0"
        component_manifest.write_text(json.dumps(data), encoding="utf-8")
        self.write("components/demo/CHANGELOG.md", "# Changelog\n\n## 2.0.0\n\n- New version.\n")
        stale = self.run_validator()
        self.assertNotEqual(0, stale.returncode)
        self.assertIn("does not exactly match generated content", stale.stderr)

    def test_catalog_normalizes_line_endings_but_rejects_content_drift(self) -> None:
        self.add_component()
        catalog = self.write_valid_catalog()
        catalog_path = self.root / "catalog.json"
        expected = validator.serialize_catalog(catalog)
        self.assertNotIn(b"\r", expected)

        catalog_path.write_bytes(expected.replace(b"\n", b"\r\n"))
        accepted = self.run_validator()
        self.assertEqual(0, accepted.returncode, accepted.stderr)

        catalog_path.write_bytes(expected.replace(b"\n", b"\r"))
        self.assertIsNone(validator.catalog_error(self.root, catalog))

        drifted = json.loads(json.dumps(catalog))
        drifted["components"][0]["version"] = "9.9.9"
        catalog_path.write_bytes(
            validator.serialize_catalog(drifted).replace(b"\n", b"\r\n")
        )
        rejected = self.run_validator()
        self.assertNotEqual(0, rejected.returncode)
        self.assertIn("does not exactly match generated content", rejected.stderr)

    def test_discovery_excludes_metadata_archives_and_symlinked_directories(self) -> None:
        self.add_component("visible")
        for relative in (
            ".git/hidden/component.json",
            ".github/hidden/component.json",
            "archive/hidden/component.json",
            "plan/hidden/component.json",
            "dist/hidden/component.json",
            "__pycache__/hidden/component.json",
        ):
            self.write_json(
                relative,
                {
                    "schema": 1,
                    "id": "hidden",
                    "type": "skill",
                    "version": "1.0.0",
                    "entrypoint": "SKILL.md",
                },
            )
        result = validator.validate_repository(self.root)
        self.assertEqual([], result.errors)
        self.assertEqual(["visible"], [record["id"] for record in result.components])

        with tempfile.TemporaryDirectory() as external_directory:
            external = Path(external_directory)
            (external / "component.json").write_text(
                json.dumps(
                    {
                        "schema": 1,
                        "id": "external",
                        "type": "skill",
                        "version": "1.0.0",
                        "entrypoint": "SKILL.md",
                    }
                ),
                encoding="utf-8",
            )
            link = self.root / "linked-components"
            try:
                link.symlink_to(external, target_is_directory=True)
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"directory symlinks are unavailable: {exc}")
            result = validator.validate_repository(self.root)
            self.assertEqual(["visible"], [record["id"] for record in result.components])

    def test_generate_catalog_is_reusable_and_sorts_by_id(self) -> None:
        components = [
            {
                "id": "z-last",
                "type": "skill",
                "version": "1.0.0",
                "path": "z",
                "entrypoint": "SKILL.md",
            },
            {
                "id": "a-first",
                "type": "prompt",
                "version": "2.0.0",
                "path": "a",
                "entrypoint": "PROMPT.md",
            },
        ]
        catalog = validator.generate_catalog(components)
        self.assertEqual(["a-first", "z-last"], [item["id"] for item in catalog["components"]])
        self.assertIsNone(catalog["components"][0]["tag"])
        self.assertEqual("skill/z-last/v1.0.0", catalog["components"][1]["tag"])
        self.assertEqual([], catalog["legacy"])

    def test_schemas_are_valid_json_with_closed_object_shapes(self) -> None:
        repository = SCRIPT_DIR.parent
        component_schema = json.loads(
            (repository / "schemas/component.schema.json").read_text(encoding="utf-8")
        )
        catalog_schema = json.loads(
            (repository / "schemas/catalog.schema.json").read_text(encoding="utf-8")
        )
        self.assertFalse(component_schema["additionalProperties"])
        self.assertEqual(
            {"schema", "id", "type", "version", "entrypoint"},
            set(component_schema["required"]),
        )
        self.assertFalse(catalog_schema["additionalProperties"])
        self.assertIn("pattern", catalog_schema["properties"]["components"]["items"]["properties"]["tag"])


if __name__ == "__main__":
    unittest.main()
