"""Regression checks for packaging the original static report publisher."""
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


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
        self.env = dict(os.environ, XDG_CONFIG_HOME=str(self.root.parent / "config"),
                        APPDATA=str(self.root.parent / "config"))

    def run_hosting(self, *args):
        return subprocess.run([sys.executable, str(SCRIPT), *args], env=self.env, text=True,
                              capture_output=True, encoding="utf-8")

    def configure(self, *options):
        result = self.run_hosting("--root", str(self.root), "configure", "--project", "research",
                                  "--public-url", "https://reports.example.invalid", *options)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result


    def publish(self, *options, success=True, url="https://reports.example.invalid", project="research"):
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--root", str(self.root), "publish", str(self.page),
             "--project", project, "--slug", "example", "--public-url", url, *options],
            env=self.env, text=True, capture_output=True, encoding="utf-8")
        self.assertEqual(result.returncode == 0, success, result.stdout + result.stderr)
        return json.loads(result.stdout) if success else result.stderr

    def test_publishes_at_the_selected_root_and_url(self):
        result = self.publish()
        self.assertEqual(result["url"], "https://reports.example.invalid/research/example/")
        self.assertEqual(self.output.read_bytes(), self.page.read_bytes())

    def test_existing_document_root_is_used_directly(self):
        self.root.mkdir()
        self.configure("--origin-url", "http://127.0.0.1:61234")
        result = self.run_hosting("publish", str(self.page), "--slug", "example", "--no-verify")
        self.assertEqual(result.returncode, 0, result.stderr)
        target = self.root / "research/example/index.html"
        self.assertEqual(target.read_bytes(), self.page.read_bytes())
        self.assertFalse((self.root / "public").exists())

    def test_retries_identical_bytes_and_protects_existing_reports(self):
        initial = self.publish()
        self.assertEqual(self.publish()["sha256"], initial["sha256"])
        self.page.write_text("<!doctype html><title>Update</title>", encoding="utf-8")
        self.publish(success=False)
        self.assertIn("Original", self.output.read_text(encoding="utf-8"))
        self.publish("--replace")
        self.assertEqual(self.output.read_bytes(), self.page.read_bytes())

    def test_saved_personal_site_is_used_by_later_publish(self):
        self.configure()
        cfg = self.root.parent / "config/skill-lifecycle-marketplace/publish-report.json"
        self.assertEqual(json.loads(cfg.read_text(encoding="utf-8"))["public_url"],
                         "https://reports.example.invalid")
        if os.name != "nt":
            self.assertEqual(cfg.stat().st_mode & 0o777, 0o600)
        result = self.run_hosting("publish", str(self.page), "--slug", "example")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(json.loads(result.stdout)["url"], "https://reports.example.invalid/research/example/")
        self.assertEqual(self.output.read_bytes(), self.page.read_bytes())

    def test_explicit_destination_overrides_saved_value_for_one_run(self):
        self.configure()
        result = self.run_hosting("publish", str(self.page), "--slug", "example",
                                  "--project", "another-project", "--public-url", "https://other.example.invalid")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("https://other.example.invalid/another-project/example/", result.stdout)
        result = self.run_hosting("publish", str(self.page), "--slug", "example")
        self.assertIn("https://reports.example.invalid/research/example/", result.stdout)

    def test_saved_origin_enables_verification_by_default(self):
        import importlib.util
        import contextlib

        self.configure("--origin-url", "http://127.0.0.1:8000")
        spec = importlib.util.spec_from_file_location("publisher", SCRIPT)
        publisher = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(publisher)
        requests = []

        def respond(request, timeout):
            self.assertEqual(request.get_header("User-agent"), "Mozilla/5.0 (compatible; publish-report)")
            url = request.full_url
            requests.append(url)
            response = io.BytesIO(self.page.read_bytes())
            response.status = 200
            response.geturl = lambda: url
            return response

        with patch.dict(os.environ, self.env), patch.object(sys, "argv", [str(SCRIPT), "publish", str(self.page),
                        "--slug", "example"]), patch.object(publisher, "urlopen", side_effect=respond), contextlib.redirect_stdout(io.StringIO()):
            publisher.main()
        self.assertEqual(requests, ["http://127.0.0.1:8000/research/example/",
                                    "https://reports.example.invalid/research/example/"])

    def test_missing_settings_explains_one_time_setup(self):
        result = self.run_hosting("publish", str(self.page), "--slug", "example")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("configure", result.stderr)
        self.assertFalse(self.output.exists())

    def test_noninteractive_tunnel_setup_requires_a_confirmed_route(self):
        self.configure()
        result = self.run_hosting("install-tunnel")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("https://reports.example.invalid -> localhost:8000", result.stderr)
        self.assertIn("--port", result.stderr)

    def test_interactive_route_can_set_the_personal_hostname_and_loopback_port(self):
        import importlib.util
        from types import SimpleNamespace

        spec = importlib.util.spec_from_file_location("report_route_test", SCRIPT)
        publisher = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(publisher)
        with (patch.object(sys, "stdin", SimpleNamespace(isatty=lambda: True)),
              patch("builtins.input", return_value="photos.example.invalid -> localhost:8512")):
            result = publisher.choose_tunnel_route("https://reports.example.invalid", None, None)
        self.assertEqual(result, ("https://photos.example.invalid", "http://127.0.0.1:8512", 8512))

    def test_custom_profile_and_no_verify_override(self):
        profile = self.root.parent / "other settings.json"
        result = self.run_hosting("--config", str(profile), "--root", str(self.root),
                                  "configure", "--project", "research",
                                  "--public-url", "https://reports.example.invalid",
                                  "--origin-url", "http://127.0.0.1:8000")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        result = self.run_hosting("--config", str(profile), "publish", str(self.page),
                                  "--slug", "example", "--no-verify")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue(self.output.is_file())

    def test_invalid_public_url_fails_before_publishing(self):
        self.publish(success=False, url="http://reports.example.invalid")
        self.assertFalse(self.output.exists())

    def test_verification_requires_an_explicit_origin(self):
        self.assertIn("--origin-url", self.publish("--verify", success=False))
        self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
