from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

import release_component as release  # noqa: E402
import validate_components as validator  # noqa: E402


class ReleaseRepositoryTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary_directory.name).resolve()
        self.component = self.root / "components/demo"
        self.component.mkdir(parents=True)
        self.write_component("1.2.3")
        self.write(
            "unrelated-repository-file.txt",
            "This file must never enter the component archive.\n",
        )
        self.regenerate_catalog()

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    def write(self, relative: str, content: str) -> Path:
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8", newline="\n")
        return path

    def write_component(self, version: str) -> None:
        manifest = {
            "schema": 1,
            "id": "demo",
            "type": "skill",
            "version": version,
            "entrypoint": "SKILL.md",
        }
        self.write(
            "components/demo/component.json", json.dumps(manifest, indent=2) + "\n"
        )
        self.write("components/demo/SKILL.md", "# Demo component\n")
        self.write(
            "components/demo/CHANGELOG.md",
            "# Changelog\n\n"
            f"## {version}\n\n"
            "- Added the current release.\n\n"
            "### Details\n\n"
            "These details belong to the current release.\n\n"
            "## 0.9.0\n\n"
            "- Older notes must not be selected.\n",
        )
        self.write("components/demo/examples/example.txt", "Example\n")

    def regenerate_catalog(self) -> None:
        result = validator.validate_repository(self.root)
        self.assertEqual([], result.errors)
        catalog = validator.generate_catalog(result.components, result.legacy)
        validator.write_catalog(self.root, catalog)

    def run_release(
        self, *arguments: str, environment: dict[str, str] | None = None
    ) -> subprocess.CompletedProcess[str]:
        process_environment = os.environ.copy()
        process_environment["PYTHONDONTWRITEBYTECODE"] = "1"
        if environment:
            process_environment.update(environment)
        return subprocess.run(
            [
                sys.executable,
                str(SCRIPT_DIR / "release_component.py"),
                "--repo-root",
                str(self.root),
                *arguments,
            ],
            cwd=self.root,
            env=process_environment,
            text=True,
            capture_output=True,
            check=False,
        )


class ReleaseTests(ReleaseRepositoryTestCase):
    def test_prompt_components_are_metadata_only_and_cannot_be_packaged(self) -> None:
        manifest_path = self.root / "components/demo/component.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["type"] = "prompt"
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        self.regenerate_catalog()
        result = self.run_release("package", "--component", "demo", "--output-dir", str(self.root / "out"))
        self.assertNotEqual(0, result.returncode)
        self.assertIn("prompt components are metadata-only and cannot be packaged", result.stderr)

    def test_verify_tag_accepts_optional_ref_prefix_and_rejects_mismatch(self) -> None:
        verified = self.run_release("verify-tag", "--tag", "refs/tags/skill/demo/v1.2.3")
        self.assertEqual(0, verified.returncode, verified.stderr)
        self.assertIn("SUCCESS: verified skill/demo/v1.2.3", verified.stdout)

        mismatches = (
            "skill/demo/v1.2.4",
            "extension/demo/v1.2.3",
            "skill/other/v1.2.3",
            "refs/tags/skill/demo/v01.2.3",
        )
        for tag in mismatches:
            with self.subTest(tag=tag):
                result = self.run_release("verify-tag", "--tag", tag)
                self.assertNotEqual(0, result.returncode)
                self.assertIn("ERROR:", result.stderr)

    def test_package_is_deterministic_and_contains_only_component(self) -> None:
        first_dir = self.root / "release-one"
        second_dir = self.root / "release-two"
        first = self.run_release(
            "package", "--component", "demo", "--output-dir", str(first_dir)
        )
        second = self.run_release(
            "package",
            "--tag",
            "refs/tags/skill/demo/v1.2.3",
            "--output-dir",
            str(second_dir),
        )
        self.assertEqual(0, first.returncode, first.stderr)
        self.assertEqual(0, second.returncode, second.stderr)

        first_archive = first_dir / "demo-1.2.3.zip"
        second_archive = second_dir / "demo-1.2.3.zip"
        archive_bytes = first_archive.read_bytes()
        self.assertEqual(archive_bytes, second_archive.read_bytes())
        digest = hashlib.sha256(archive_bytes).hexdigest()
        self.assertEqual(
            f"{digest}  demo-1.2.3.zip\n",
            (first_dir / "demo-1.2.3.sha256").read_text(encoding="utf-8"),
        )
        self.assertEqual(
            (first_dir / "demo-1.2.3.sha256").read_bytes(),
            (second_dir / "demo-1.2.3.sha256").read_bytes(),
        )

        with zipfile.ZipFile(first_archive) as archive:
            names = archive.namelist()
            self.assertEqual(sorted(names), names)
            self.assertIn("demo/", names)
            self.assertEqual({"demo"}, {name.split("/", 1)[0] for name in names})
            self.assertTrue(all(name.startswith("demo/") for name in names))
            self.assertNotIn("demo-1.2.3.zip", names)
            self.assertFalse(any("unrelated-repository" in name for name in names))
            self.assertEqual("# Demo component\n", archive.read("demo/SKILL.md").decode("utf-8"))
            self.assertEqual("Example\n", archive.read("demo/examples/example.txt").decode("utf-8"))
            for info in archive.infolist():
                self.assertEqual(release.FIXED_ZIP_TIMESTAMP, info.date_time)

        notes = (first_dir / "release-notes.md").read_text(encoding="utf-8")
        self.assertTrue(notes.startswith("## 1.2.3\n"))
        self.assertIn("### Details", notes)
        self.assertNotIn("## 0.9.0", notes)
        self.assertNotIn("Older notes", notes)

    def test_missing_matching_changelog_section_fails_before_packaging(self) -> None:
        self.write_component("1.3.0")
        self.regenerate_catalog()
        # Keep the reviewed version in place, but remove its exact heading.
        self.write(
            "components/demo/CHANGELOG.md",
            "# Changelog\n\n## 1.2.3\n\n- Previous release only.\n",
        )
        output = self.root / "release"
        result = self.run_release(
            "package", "--component", "demo", "--output-dir", str(output)
        )
        self.assertNotEqual(0, result.returncode)
        self.assertIn("no exact '## 1.3.0' section", result.stderr)
        self.assertFalse((output / "demo-1.3.0.zip").exists())

    def test_secret_key_env_credential_and_cache_paths_are_rejected(self) -> None:
        rejected_paths = (
            ".env",
            ".env.production",
            "secrets/token.txt",
            "credentials/config.txt",
            "private.PEM",
            "private.key",
            "certificate.p12",
            "certificate.pfx",
            "__pycache__/module.pyc",
            "tool.cache",
        )
        for index, relative in enumerate(rejected_paths):
            with self.subTest(path=relative):
                target = self.component / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text("synthetic test placeholder\n", encoding="utf-8")
                output = self.root / f"rejected-release-{index}"
                with self.assertRaises(release.ReleaseError):
                    release.package_component(
                        self.root, component="demo", output_dir=output
                    )
                self.assertFalse((output / "demo-1.2.3.zip").exists())
                top_level = self.component / relative.split("/", 1)[0]
                if top_level == self.component / relative:
                    top_level.unlink()
                else:
                    shutil.rmtree(top_level)

    def test_symlinked_component_file_is_rejected(self) -> None:
        outside = self.write("outside.txt", "Not package content\n")
        link = self.component / "linked.txt"
        try:
            link.symlink_to(outside)
        except (OSError, NotImplementedError) as exc:
            self.skipTest(f"file symlinks are unavailable: {exc}")
        with self.assertRaisesRegex(release.ReleaseError, "symlinked file"):
            release.package_component(
                self.root, component="demo", output_dir=self.root / "release"
            )

    def test_catalog_drift_and_unsafe_manifest_path_fail_closed(self) -> None:
        manifest = self.component / "component.json"
        data = json.loads(manifest.read_text(encoding="utf-8"))
        data["entrypoint"] = "../outside.txt"
        manifest.write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaisesRegex(release.ReleaseError, "invalid entrypoint"):
            release.package_component(
                self.root, component="demo", output_dir=self.root / "release"
            )

        self.write_component("1.2.3")
        # A hand-edited path in the reviewed catalog is never used when stale.
        catalog_path = self.root / "catalog.json"
        catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
        catalog["components"][0]["path"] = "../outside"
        catalog_path.write_text(json.dumps(catalog), encoding="utf-8")
        with self.assertRaisesRegex(release.ReleaseError, "does not exactly match"):
            release.package_component(
                self.root, component="demo", output_dir=self.root / "release"
            )

    def test_legacy_records_cannot_be_packaged(self) -> None:
        self.write("legacy/PROMPT.md", "Legacy prompt\n")
        self.write(
            "legacy-components.json",
            json.dumps(
                {
                    "schema": 1,
                    "legacy_components": [
                        {
                            "id": "legacy-demo",
                            "type": "prompt",
                            "path": "legacy",
                            "entrypoint": "PROMPT.md",
                            "reason": "No reviewed version exists.",
                        }
                    ],
                }
            ),
        )
        self.regenerate_catalog()
        with self.assertRaisesRegex(release.ReleaseError, "cannot be packaged"):
            release.package_component(
                self.root, component="legacy-demo", output_dir=self.root / "release"
            )

    def test_github_output_and_prerelease_detection(self) -> None:
        version = "2.0.0-rc.1+build.5"
        self.write_component(version)
        self.regenerate_catalog()
        github_output = self.root / "github-output.txt"
        github_output.write_text("existing=value\n", encoding="utf-8")
        output = self.root / "release"
        result = self.run_release(
            "package",
            "--component",
            "demo",
            "--output-dir",
            str(output),
            environment={"GITHUB_OUTPUT": str(github_output)},
        )
        self.assertEqual(0, result.returncode, result.stderr)
        lines = github_output.read_text(encoding="utf-8").splitlines()
        values = dict(line.split("=", 1) for line in lines)
        self.assertEqual("value", values["existing"])
        self.assertEqual("demo", values["component"])
        self.assertEqual(version, values["version"])
        self.assertEqual(f"skill/demo/v{version}", values["tag"])
        self.assertEqual("true", values["prerelease"])
        self.assertEqual(str(output / f"demo-{version}.zip"), values["archive"])
        self.assertEqual(str(output / f"demo-{version}.sha256"), values["checksum"])
        self.assertEqual(str(output / "release-notes.md"), values["notes"])
        for key in ("archive", "checksum", "notes"):
            self.assertTrue(Path(values[key]).is_file(), key)

    def test_release_notes_extraction_requires_an_exact_heading(self) -> None:
        text = "# Changelog\n\n## 1.0.0-beta\n\n- Beta.\n\n## 1.0.0\n\n- Stable.\n"
        self.assertEqual("## 1.0.0\n\n- Stable.\n", release.extract_changelog_section(text, "1.0.0"))
        self.assertIsNone(release.extract_changelog_section("## 1.0.0 - dated\n", "1.0.0"))


if __name__ == "__main__":
    unittest.main()
