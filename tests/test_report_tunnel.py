"""Verify user-level service provisioning with fake service managers."""
from contextlib import nullcontext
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

    def run_provisioning(self, platform, port=8123, startup_error=None):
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
            self.tunnel.install_services(self.root, self.managed, self.config, self.input_token,
                                         SCRIPTS / "hosting.py", port)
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
              patch.dict(os.environ, {"TUNNEL_TOKEN": "synthetic-inherited-token"}),
              patch.object(os, "execve") as execute):
            connector.main()
        executable, argv, env = execute.call_args.args
        self.assertEqual(executable, "/usr/bin/cloudflared")
        self.assertEqual(argv[-2:], ["--token-file", "tunnel.token"])
        self.assertIn("empty.yml", argv)
        self.assertNotIn("TUNNEL_TOKEN", env)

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
