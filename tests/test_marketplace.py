import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PLUGIN = Path("plugins/marketplace-maintenance")
SKILL = PLUGIN / "skills/skill-manager"
CODEX = Path(".agents/plugins/marketplace.json")
CLAUDE = Path(".claude-plugin/marketplace.json")


class MarketplaceTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / "project with spaces"
        shutil.copytree(ROOT, self.root, ignore=shutil.ignore_patterns(".git", "__pycache__"))
        self.config = self.root / "marketplace.json"
        # Exercises must start from the same unpublished state after real release configuration.
        config = self.read("marketplace.json")
        config["github"] = {"organization": None, "repository": None,
                            "default_branch": "main", "release_branch": "main"}
        config["maintainer"] = {"name": None, "email": None}
        config["license"] = None
        config.pop("license_policy", None)
        config["plugins"] = {"marketplace-maintenance": config["plugins"]["marketplace-maintenance"]}
        for folder in (self.root / "plugins").iterdir():
            if folder.is_dir() and folder.name not in config["plugins"]:
                shutil.rmtree(folder)
        for plugin in config["plugins"].values():
            plugin["release_review"] = "pending"
            plugin.pop("review_sha256", None)
        (self.root / "LICENSE").unlink(missing_ok=True)
        self.write_config(config)

    def run_tool(self, *args, success=True):
        result = subprocess.run([sys.executable, "tools/marketplace.py", *args],
                                cwd=self.root, text=True, capture_output=True, encoding="utf-8")
        self.assertEqual(result.returncode == 0, success, result.stdout + result.stderr)
        return result.stdout + result.stderr

    def read(self, path):
        return json.loads((self.root / path).read_text(encoding="utf-8"))

    def write_config(self, value):
        self.config.write_text(json.dumps(value), encoding="utf-8")

    def test_native_manifest_generation_and_idempotence(self):
        self.run_tool("generate")
        self.assertEqual(self.read(CODEX)["plugins"][0]["source"],
                         {"source": "local", "path": "./plugins/marketplace-maintenance"})
        self.assertEqual(self.read(CLAUDE)["plugins"][0]["source"], "./plugins/marketplace-maintenance")
        self.assertEqual(self.read(PLUGIN / "plugin.json")["name"], "marketplace-maintenance")
        result = self.run_tool("generate")
        self.assertIn("0 changed", result)
        self.run_tool("check")

    def test_version_propagates_to_manifests_and_installed_lifecycle(self):
        config = self.read("marketplace.json")
        config["plugins"]["marketplace-maintenance"]["version"] = "0.2.7"
        self.write_config(config)
        self.run_tool("check", success=False)
        self.run_tool("generate")
        for path, key in ((PLUGIN / "plugin.json", "version"),
                          (PLUGIN / ".claude-plugin/plugin.json", "version"),
                          (SKILL / "references/lifecycle.json", "plugin_version")):
            self.assertEqual(self.read(path)[key], "0.2.7")

    def test_release_blocks_pending_identity_and_license(self):
        self.run_tool("generate")
        output = self.run_tool("readiness", success=False)
        self.assertIn("maintainer.email", output)
        self.assertIn("license", output.lower())

    def test_offline_skill_zip_contains_lifecycle_metadata(self):
        import zipfile

        self.run_tool("generate")
        out = Path(self.tmp.name) / "zip output"
        self.run_tool("package", "--out", str(out))
        archives = list(out.glob("skill-manager-*.zip"))
        self.assertEqual(len(archives), 1)
        with zipfile.ZipFile(archives[0]) as archive:
            self.assertIn("skill-manager/SKILL.md", archive.namelist())
            metadata = json.loads(archive.read("skill-manager/references/lifecycle.json"))
            self.assertEqual(metadata["skill"], "skill-manager")
            self.assertIsNone(metadata["repository"])
        independent_out = Path(self.tmp.name) / "independent archive"
        self.run_tool("package", "--out", str(independent_out))
        self.assertEqual(archives[0].read_bytes(), (independent_out / archives[0].name).read_bytes())
        self.run_tool("package", "--out", str(out), "--release", success=False)

    def test_bad_skill_name_is_reported(self):
        self.run_tool("generate")
        filepath = self.root / SKILL / "SKILL.md"
        filepath.write_text(filepath.read_text(encoding="utf-8").replace("name: skill-manager", "name: Invalid"),
                            encoding="utf-8")
        self.assertIn("name", self.run_tool("check", success=False))

    def test_new_plugin_is_discoverable_after_registration(self):
        config = self.read("marketplace.json")
        config["plugins"]["example"] = {"version": "0.1.0", "description": "Example integration",
                                        "category": "Productivity", "status": "active",
                                        "release_review": "pending", "skills": ["sample"]}
        self.write_config(config)
        folder = self.root / "plugins/example/skills/sample"
        folder.mkdir(parents=True)
        (folder / "SKILL.md").write_text(
            "---\nname: sample\ndescription: Sample skill for test fixtures.\n---\n\n"
            "# Sample\n\nRead [Lifecycle](references/lifecycle.md).\n", encoding="utf-8")
        self.run_tool("generate")
        self.run_tool("check")
        self.assertIn("example", {x["name"] for x in self.read(CODEX)["plugins"]})

    def test_secret_scanner_redacts_credential_values(self):
        self.run_tool("generate")
        credential = "ghp_" + "x" * 36
        (self.root / SKILL / "secret.txt").write_text(credential, encoding="utf-8")
        output = self.run_tool("check", success=False)
        self.assertIn("secret.txt", output)
        self.assertNotIn(credential, output)

    def test_local_configuration_refreshes_links_without_network(self):
        self.run_tool("generate")
        self.run_tool("configure", "--organization", "sample-org", "--repository", "sample-repo",
                      "--maintainer", "Sample Team", "--email", "skills@example.org", "--release-branch", "stable")
        meta = self.read(SKILL / "references/lifecycle.json")
        self.assertEqual(meta["repository"], "https://github.com/sample-org/sample-repo")
        self.assertEqual(meta["maintainer"]["email"], "skills@example.org")
        self.assertTrue(meta["source_url"].endswith("/" + (SKILL / "SKILL.md").as_posix()))
        for readme in ("README.md", "README.en.md"):
            contents = (self.root / readme).read_text(encoding="utf-8")
            self.assertIn("**Source** `https://github.com/sample-org/sample-repo.git`", contents)
            self.assertIn("**Git ref** `stable`", contents)
        self.run_tool("check")

    def test_yaml_duplicate_keys_fail_validation(self):
        self.run_tool("generate")
        entry = self.root / SKILL / "SKILL.md"
        entry.write_text(entry.read_text(encoding="utf-8").replace("name: skill-manager", "name: wrong\nname: skill-manager"),
                         encoding="utf-8")
        self.assertRegex(self.run_tool("check", success=False), re.compile("duplicate", re.I))

    def git(self, *args):
        result = subprocess.run(["git", *args], cwd=self.root, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace"))

    def commit(self, message):
        self.git("add", "-A")
        self.git("-c", "user.name=Marketplace Test", "-c", "user.email=test@example.invalid",
                 "commit", "-m", message)

    def approved_project(self):
        self.git("init", "-b", "main")
        config = self.read("marketplace.json")
        config["github"].update(organization="test-org", repository="test-project")
        config["maintainer"].update(name="Imaginary Test Maintainer", email="test-team@sample-domain.dev")
        config["license"] = "Test-only"
        self.write_config(config)
        (self.root / "LICENSE").write_text("Synthetic fixture license text.\n", encoding="utf-8")
        self.run_tool("generate")
        self.run_tool("record-review", "marketplace-maintenance")
        self.commit("Approved test snapshot")

    def test_release_gate_accepts_a_clean_approved_test_project(self):
        self.approved_project()
        self.run_tool("readiness")
        (self.root / SKILL / ".DS_Store").write_text("private ignored fixture")
        out = Path(self.tmp.name) / "release"
        self.run_tool("package", "--release", "--tag", "marketplace-v0.1.0", "--out", str(out))
        import zipfile

        with zipfile.ZipFile(next(out.glob("*-plugin.zip"))) as package:
            self.assertIn("LICENSE", package.namelist())
            self.assertFalse(any(".DS_Store" in name for name in package.namelist()))

    def test_history_scan_blocks_deleted_secret(self):
        self.approved_project()
        path = self.root / "history-creds.txt"
        path.write_text("ghp_" + "p" * 36, encoding="utf-8")
        self.commit("Add history fixture")
        path.unlink()
        self.commit("Remove history fixture")
        output = self.run_tool("readiness", success=False)
        self.assertRegex(output, r"history [a-f0-9]+ history-creds.txt: possible GitHub credential")

    def test_explicit_unlicensed_release_contains_no_license(self):
        import zipfile

        self.git("init", "-b", "main")
        self.run_tool("configure", "--organization", "test-org", "--repository", "test-project",
                      "--maintainer", "Test Maintainer", "--email", "test-team@sample-domain.dev",
                      "--unlicensed")
        self.run_tool("record-review", "marketplace-maintenance")
        self.commit("Approve this unlicensed snapshot")
        self.run_tool("readiness", "--tag", "marketplace-v0.1.0")
        out = Path(self.tmp.name) / "unlicensed release"
        self.run_tool("package", "--release", "--tag", "marketplace-v0.1.0", "--out", str(out))
        with zipfile.ZipFile(next(out.glob("*-plugin.zip"))) as package:
            self.assertNotIn("LICENSE", package.namelist())
            self.assertNotIn("license", json.loads(package.read("plugin.json")))

    def test_changed_package_requires_new_version_after_release(self):
        self.approved_project()
        self.git("tag", "marketplace-v0.1.0")
        self.assertIn("unique", self.run_tool("readiness", "--tag", "marketplace-v0.1.0", success=False))
        entry = self.root / SKILL / "SKILL.md"
        with entry.open("a", encoding="utf-8") as handle:
            handle.write("\nAdditional verified workflow example.\n")
        self.commit("Change package contents")
        output = self.run_tool("readiness", "--tag", "marketplace-v0.1.1", success=False)
        self.assertIn("reuse a released version", output)
        config = self.read("marketplace.json")
        config["plugins"]["marketplace-maintenance"]["version"] = "0.1.1"
        self.write_config(config)
        self.run_tool("generate")
        self.commit("Bump the changed package")
        self.assertIn("review", self.run_tool("readiness", "--tag", "marketplace-v0.1.1", success=False))
        self.run_tool("record-review", "marketplace-maintenance")
        self.commit("Review this version")
        self.run_tool("readiness", "--tag", "marketplace-v0.1.1")

    def test_root_license_change_affects_released_package_version(self):
        self.approved_project()
        self.git("tag", "marketplace-v0.1.0")
        (self.root / "LICENSE").write_text("Different synthetic fixture license.", encoding="utf-8")
        self.run_tool("record-review", "marketplace-maintenance")
        self.commit("Change release license payload")
        self.assertIn("reuse a released version", self.run_tool("readiness", success=False))

    def test_history_scan_includes_annotated_tag_messages(self):
        self.approved_project()
        credential = "ghp_" + "T" * 36
        self.git("-c", "user.name=Marketplace Test", "-c", "user.email=test@example.invalid",
                 "tag", "-a", "tag-with-synthetic-fixture", "-m", credential)
        output = self.run_tool("readiness", success=False)
        self.assertIn("annotated tag", output)
        self.assertNotIn(credential, output)

    def test_mcp_only_plugin_converts_supported_native_transport(self):
        config = self.read("marketplace.json")
        config["plugins"]["fixture-mcp"] = {"version": "0.1.0", "description": "Transport test",
                                            "category": "Productivity", "status": "active",
                                            "release_review": "pending", "skills": [], "mcp": True}
        self.write_config(config)
        base = self.root / "plugins/fixture-mcp"
        base.mkdir()
        (base / "mcp.json").write_text(json.dumps({
            "$schema": "https://agent-plugins.org/schemas/1.0.0/mcp.schema.json",
            "mcpServers": {"fixture": {"type": "streamable-http", "url": "https://endpoint.example.invalid/mcp",
                                       "headers": {"Authorization": "Bearer ${FIXTURE_TOKEN}"}}}
        }), encoding="utf-8")
        self.run_tool("generate")
        self.run_tool("check")
        server = self.read("plugins/fixture-mcp/.mcp.json")["mcpServers"]["fixture"]
        self.assertEqual(server["type"], "http")
        self.assertEqual(server["headers"]["Authorization"], "Bearer ${FIXTURE_TOKEN}")

    def test_configure_copies_only_the_approved_license_file(self):
        source = Path(self.tmp.name) / "approved.txt"
        source.write_text("Synthetic license text.\n", encoding="utf-8")
        self.run_tool("configure", "--license-file", str(source), success=False)
        self.run_tool("configure", "--license", "Test-only", "--license-file", str(source))
        self.assertEqual(source.read_bytes(), (self.root / "LICENSE").read_bytes())
        source.write_text("Different synthetic text.\n", encoding="utf-8")
        self.run_tool("configure", "--license-file", str(source), success=False)
        self.assertEqual((self.root / "LICENSE").read_text(encoding="utf-8"), "Synthetic license text.\n")

    def test_display_name_regenerates_localized_readme(self):
        self.run_tool("configure", "--name", "fixture-collection", "--display-name", "Fixture Collection")
        self.assertIn("# Fixture Collection", (self.root / "README.md").read_text(encoding="utf-8"))
        self.assertIn("**Fixture Collection**",
                      (self.root / "README.en.md").read_text(encoding="utf-8"))
        self.assertEqual(self.read(CODEX)["name"], "fixture-collection")


if __name__ == "__main__":
    unittest.main()
