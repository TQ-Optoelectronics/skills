"""Verify user-level service provisioning with fake service managers."""
from contextlib import nullcontext
import hashlib
import io
import json
import importlib
import os
import plistlib
import sys
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch


SCRIPTS = (Path(__file__).resolve().parents[1] /
           "plugins/visual-reports/skills/publish-report/scripts")


class ReportTunnelTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.managed = self.root / "private directory %"
        self.config = self.root / "publishing config.json"
        self.config.write_text("{}", encoding="utf-8")
        self.input_token = self.root / "supplied token.txt"
        self.secret = b"synthetic-tunnel-token-for-tests"
        self.input_token.write_bytes(self.secret + b"\n")
        with patch.object(sys, "path", [str(SCRIPTS), *sys.path]):
            self.tunnel = importlib.import_module("tunnel")

    def run_provisioning(self, platform, port=8123, startup_error=None, use_saved_token=False):
        calls = []

        def simulate(command, **kwargs):
            calls.append(command)
            if command[-1] == "--help":
                return SimpleNamespace(returncode=0, stdout=b"--token-file", stderr=b"")
            if command[0].endswith("launchctl") and command[1] == "print" and "/org." in command[2]:
                found = any(call[1] == "bootstrap" for call in calls[:-1])
                return SimpleNamespace(returncode=0 if found else 1)
            return SimpleNamespace(returncode=0)

        with (patch.object(self.tunnel.sys, "platform", platform),
              patch.object(self.tunnel.Path, "home", return_value=self.root),
              patch.object(self.tunnel.shutil, "which", side_effect=lambda command: f"/mock/bin/{command}"),
              patch.object(self.tunnel.os, "getuid", create=True, return_value=501),
              patch.object(self.tunnel.subprocess, "run", side_effect=simulate),
              patch.object(self.tunnel, "setup_lock", return_value=nullcontext()),
              patch.object(self.tunnel, "port_open", return_value=False),
              patch.object(self.tunnel, "wait_for_origin", side_effect=startup_error)):
            self.tunnel.install_services(self.root, self.managed, self.config, None if use_saved_token else self.input_token,
                                         SCRIPTS / "hosting.py", port,
                                         json.dumps({"origin_url": f"http://127.0.0.1:{port}"}).encode())
        return calls

    def test_systemd_user_services_use_token_file_and_copy_stable_runtime(self):
        calls = self.run_provisioning("linux")
        units = self.root / "systemd/user"
        origin = (units / "skill-lifecycle-report-origin.service").read_bytes()
        tunnel = (units / "skill-lifecycle-report-tunnel.service").read_bytes()
        self.assertIn(b"8123", origin)
        self.assertIn(b"private directory %%", tunnel)
        self.assertIn(b"connector.py", tunnel)
        self.assertIn(b"tunnel.token", tunnel)
        self.assertNotIn(self.secret, tunnel + origin)
        self.assertTrue((self.managed / "hosting.py").is_file())
        self.assertTrue(any(command[1:3] == ["--user", "enable"] for command in calls))
        token_file = self.managed / "tunnel.token"
        self.assertEqual(token_file.read_bytes().strip(), self.secret)
        if os.name != "nt":
            self.assertEqual(token_file.stat().st_mode & 0o777, 0o600)

    def test_macos_launch_agents_run_at_login_and_use_token_file(self):
        calls = self.run_provisioning("darwin")
        agents = self.root / "Library/LaunchAgents"
        origin = plistlib.loads((agents / "org.skill-lifecycle.report-origin.plist").read_bytes())
        tunnel_bytes = (agents / "org.skill-lifecycle.report-tunnel.plist").read_bytes()
        connector = plistlib.loads(tunnel_bytes)
        self.assertTrue(origin["RunAtLoad"] and connector["KeepAlive"])
        self.assertEqual(connector["ProgramArguments"][-1], str(self.managed / "tunnel.token"))
        self.assertNotIn(self.secret, tunnel_bytes)
        self.assertEqual(sum(command[1:3] == ["bootstrap", "gui/501"] for command in calls), 2)

    def test_failed_restart_restores_old_token_and_origin_service(self):
        self.run_provisioning("linux")
        self.input_token.write_bytes(b"synthetic-replacement-token")
        with self.assertRaisesRegex(ValueError, "Previous service setup was restored"):
            self.run_provisioning("linux", port=8124, startup_error=ValueError("Origin offline"))
        self.assertEqual((self.managed / "tunnel.token").read_bytes().strip(), self.secret)
        unit = self.root / "systemd/user/skill-lifecycle-report-origin.service"
        self.assertIn(b"8123", unit.read_bytes())
        self.assertNotIn(b"8124", unit.read_bytes())
        self.assertIn("8123", self.config.read_text(encoding="utf-8"))

    def test_second_profile_cannot_take_over_existing_services(self):
        self.run_provisioning("linux")
        self.config = self.root / "another profile.json"
        self.config.write_text("{}", encoding="utf-8")
        self.input_token.write_bytes(b"synthetic-replacement-token")
        with self.assertRaisesRegex(ValueError, "another publishing profile"):
            self.run_provisioning("linux")
        self.assertEqual((self.managed / "tunnel.token").read_bytes().strip(), self.secret)

    def test_connector_passes_no_inherited_token_to_cloudflared(self):
        with patch.object(sys, "path", [str(SCRIPTS), *sys.path]):
            connector = importlib.import_module("connector")
        with (patch.object(sys, "argv", ["connector.py", "/usr/bin/cloudflared", "empty.yml", "tunnel.token"]),
              patch.dict(os.environ, {"TUNNEL_TOKEN": "synthetic-inherited-token", "TUNNEL_TRANSPORT_PROTOCOL": "quic", "TUNNEL_LOGLEVEL": "debug"}, clear=True),
              patch.object(os, "execve") as execute):
            connector.main()
        executable, argv, env = execute.call_args.args
        self.assertEqual(executable, "/usr/bin/cloudflared")
        self.assertEqual(argv[-2:], ["--token-file", "tunnel.token"])
        self.assertIn("empty.yml", argv)
        self.assertNotIn("TUNNEL_TOKEN", env)
        self.assertNotIn("TUNNEL_TRANSPORT_PROTOCOL", env)
        self.assertNotIn("TUNNEL_LOGLEVEL", env)
        self.assertEqual(argv[argv.index("--protocol") + 1], "http2")

    def test_refresh_reuses_the_approved_profiles_saved_token(self):
        self.run_provisioning("linux")
        self.input_token.unlink()
        self.run_provisioning("linux", use_saved_token=True)
        self.assertEqual((self.managed / "tunnel.token").read_bytes().strip(), self.secret)

    def test_missing_cloudflared_bootstraps_a_verified_user_binary(self):
        with patch.object(sys, "path", [str(SCRIPTS), *sys.path]):
            bootstrap = importlib.import_module("cloudflared_install")
        binary = b"synthetic test binary"
        asset = "cloudflared-linux-arm64"
        base = "https://github.com/cloudflare/cloudflared/releases/download/2026.12.0/"
        release = {"tag_name": "2026.12.0", "assets": [{"name": asset, "size": len(binary),
            "browser_download_url": base + asset, "digest": "sha256:" + hashlib.sha256(binary).hexdigest()}]}
        with (patch.object(bootstrap.sys, "platform", "linux"),
              patch.object(bootstrap.platform, "machine", return_value="aarch64"),
              patch.object(bootstrap.shutil, "which", return_value=None),
              patch.object(bootstrap, "supports_token_file", return_value=True),
              patch.object(bootstrap, "urlopen", side_effect=[
                  io.BytesIO(json.dumps(release).encode()), io.BytesIO(b"0" * len(binary)),
                  io.BytesIO(json.dumps(release).encode()), io.BytesIO(binary)])):
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                bootstrap.resolve_cloudflared(self.managed)
            self.assertFalse((self.managed / "bin").exists())
            installed = bootstrap.resolve_cloudflared(self.managed)
        self.assertEqual(installed, self.managed / "bin" / f"2026.12.0-{hashlib.sha256(binary).hexdigest()}" / "cloudflared")
        self.assertEqual(installed.read_bytes(), binary)
        if os.name != "nt":
            self.assertEqual(installed.stat().st_mode & 0o777, 0o700)

    def test_cached_connector_versions_sort_numerically_and_allow_refresh(self):
        with patch.object(sys, "path", [str(SCRIPTS), *sys.path]):
            bootstrap = importlib.import_module("cloudflared_install")
        paths = [self.managed / "bin" / (version + "-" + "0" * 64) / "cloudflared"
                 for version in ("2026.9.1", "2026.12.0")]
        for path in paths:
            path.parent.mkdir(parents=True)
            path.touch()
        with (patch.object(bootstrap, "supports_token_file", return_value=True),
              patch.object(bootstrap, "download_binary", return_value=paths[1]) as download):
            self.assertEqual(bootstrap.resolve_cloudflared(self.managed), paths[1])
            download.assert_not_called()
            self.assertEqual(bootstrap.resolve_cloudflared(self.managed, update=True), paths[1])
            download.assert_called_once_with(self.managed / "bin")

    def test_unmanaged_service_is_not_replaced(self):
        unit = self.root / "systemd/user/skill-lifecycle-report-origin.service"
        unit.parent.mkdir(parents=True)
        unit.write_text("Existing personal service", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "already exists"):
            self.run_provisioning("linux")
        self.assertEqual(unit.read_text(encoding="utf-8"), "Existing personal service")
        self.assertFalse((self.managed / "tunnel.token").exists())


if __name__ == "__main__":
    unittest.main()
