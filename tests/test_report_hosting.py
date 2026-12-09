"""Regression checks for packaging the original static report publisher."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = (Path(__file__).resolve().parents[1] /
          "plugins/visual-reports/skills/publish-report/scripts/hosting.py")


class ReportHostingTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "site root"
        self.page = Path(tmp.name) / "source.html"
        self.page.write_text("<!doctype html><title>Original</title>", encoding="utf-8")
        self.output = self.root / "public/research/example/index.html"

    def publish(self, *options, success=True, url="https://reports.example.invalid", project="research"):
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--root", str(self.root), "publish", str(self.page),
             "--project", project, "--slug", "example", "--public-url", url, *options],
            text=True, capture_output=True, encoding="utf-8")
        self.assertEqual(result.returncode == 0, success, result.stdout + result.stderr)
        return json.loads(result.stdout) if success else result.stderr

    def test_publishes_at_the_selected_root_and_url(self):
        result = self.publish()
        self.assertEqual(result["url"], "https://reports.example.invalid/research/example/")
        self.assertEqual(self.output.read_bytes(), self.page.read_bytes())

    def test_retries_identical_bytes_and_protects_existing_reports(self):
        initial = self.publish()
        self.assertEqual(self.publish()["sha256"], initial["sha256"])
        self.page.write_text("<!doctype html><title>Update</title>", encoding="utf-8")
        self.publish(success=False)
        self.assertIn("Original", self.output.read_text(encoding="utf-8"))
        self.publish("--replace")
        self.assertEqual(self.output.read_bytes(), self.page.read_bytes())

    def test_invalid_public_url_fails_before_publishing(self):
        self.publish(success=False, url="http://reports.example.invalid")
        self.assertFalse(self.output.exists())

    def test_verification_requires_an_explicit_origin(self):
        self.assertIn("--origin-url", self.publish("--verify", success=False))
        self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
