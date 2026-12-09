"""Install an account-scoped report origin and Cloudflare Tunnel connector."""
from contextlib import contextmanager
from http.client import HTTPConnection, HTTPException
import json
import os
from pathlib import Path
import plistlib
import shutil
import socket
import subprocess
import sys
import time

from hosting import write_private


MANAGED = "Managed by the publish-report Skill"
SYSTEMD_NAMES = ("skill-lifecycle-report-origin.service", "skill-lifecycle-report-tunnel.service")
LAUNCHD_LABELS = ("org.skill-lifecycle.report-origin", "org.skill-lifecycle.report-tunnel")


def executable(name):
    command = shutil.which(name)
    if command is None:
        raise ValueError(f"Install {name} before setting up the report Tunnel")
    return command


def run(command, *, required=True):
    action = command[2] if command[1] == "--user" else command[1]
    try:
        result = subprocess.run(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=40)
    except subprocess.TimeoutExpired as exc:
        raise ValueError(f"Service manager timed out during {action}") from exc
    if required and result.returncode != 0:
        raise ValueError(f"Service manager failed during {action}. Check your user services.")
    return result.returncode


def systemd_unit(command, description, dependencies=""):
    arguments = []
    for arg in command:
        if any(char in arg for char in "\x00\r\n"):
            raise ValueError("Service paths must not contain line breaks")
        escaped = arg.replace("%", "%%").replace("\\", "\\\\").replace('"', '\\"')
        arguments.append(f'"{escaped}"')
    return (f"# {MANAGED}\n[Unit]\nDescription={description}\n{dependencies}"
            f"\n[Service]\nExecStart=:{' '.join(arguments)}\nRestart=on-failure\nRestartSec=5\n"
            "\n[Install]\nWantedBy=default.target\n").encode("utf-8")


def launch_agent(label, command):
    content = plistlib.dumps({"Label": label, "ProgramArguments": command, "RunAtLoad": True,
                              "KeepAlive": True, "ThrottleInterval": 5})
    header, remainder = content.split(b"\n", 1)
    return header + f"\n<!-- {MANAGED} -->\n".encode() + remainder


def port_open(port):
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.3):
            return True
    except OSError:
        return False


def wait_for_origin(port):
    for _ in range(12):
        conn = HTTPConnection("127.0.0.1", port, timeout=0.5)
        try:
            conn.request("GET", "/")
            reply = conn.getresponse()
            if reply.status == 200 and reply.read(128) == b"Video report origin\n":
                return
        except (OSError, HTTPException):
            pass
        finally:
            conn.close()
        time.sleep(0.25)
    raise ValueError(f"The report origin did not start on port {port}")


@contextmanager
def setup_lock(directory):
    import fcntl

    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (directory / "setup.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise ValueError("Another report Tunnel setup is in progress") from exc
        yield


def systemd_actions(manager, paths):
    run([*manager, "show-environment"])
    prior_started = [path.exists() and run([*manager, "is-active", "--quiet", name], required=False) == 0
                     for path, name in zip(paths, SYSTEMD_NAMES)]
    prior_enabled = [path.exists() and run([*manager, "is-enabled", "--quiet", name], required=False) == 0
                     for path, name in zip(paths, SYSTEMD_NAMES)]

    def start():
        run([*manager, "daemon-reload"])
        run([*manager, "enable", *(str(path) for path in paths)])
        run([*manager, "restart", *SYSTEMD_NAMES])
        for name in SYSTEMD_NAMES:
            run([*manager, "is-active", "--quiet", name])

    def stop():
        run([*manager, "stop", *SYSTEMD_NAMES], required=False)
        run([*manager, "disable", *SYSTEMD_NAMES], required=False)

    def restore():
        run([*manager, "daemon-reload"])
        for path, name, enabled, started in zip(paths, SYSTEMD_NAMES, prior_enabled, prior_started):
            if enabled:
                run([*manager, "enable", str(path)])
            if started:
                run([*manager, "start", name])

    return start, stop, restore


def launchd_actions(manager, domain, paths):
    run([manager, "print", domain])
    targets = [f"{domain}/{label}" for label in LAUNCHD_LABELS]
    prior_loaded = [path.exists() and run([manager, "print", target], required=False) == 0
                    for path, target in zip(paths, targets)]

    def stop():
        for target in reversed(targets):
            if run([manager, "print", target], required=False) == 0:
                run([manager, "bootout", target])

    def start():
        stop()
        for target, path in zip(targets, paths):
            run([manager, "enable", target])
            run([manager, "bootstrap", domain, str(path)])
            run([manager, "print", target])

    def restore():
        for path, loaded in zip(paths, prior_loaded):
            if loaded:
                run([manager, "bootstrap", domain, str(path)])

    return start, stop, restore


def install_services(config_home, managed, config, token_file, publisher, port):
    if not (sys.platform.startswith("linux") or sys.platform == "darwin"):
        raise ValueError("User-level Tunnel setup is supported on Linux with systemd and on macOS")
    cloudflared = executable("cloudflared")
    try:
        help_text = subprocess.run([cloudflared, "tunnel", "run", "--help"],
                                   capture_output=True, timeout=10)
    except subprocess.TimeoutExpired as exc:
        raise ValueError("Could not check cloudflared --token-file support") from exc
    if help_text.returncode or b"--token-file" not in help_text.stdout + help_text.stderr:
        raise ValueError("Install a cloudflared version with --token-file support (2025.4.0 or later)")

    with token_file.expanduser().open("rb") as source:
        raw = source.read(32_001)
    token = raw.strip()
    if not token or len(raw) > 32_000 or any(value <= 32 or value >= 127 for value in token):
        raise ValueError("The Tunnel token file must contain just the token on one line")

    stable_runtime = managed / "hosting.py"
    stable_token = managed / "tunnel.token"
    cloud_config = managed / "cloudflared.yml"
    launch_script = managed / "connector.py"
    state_file = managed / "service-settings.json"
    origin = [sys.executable, str(stable_runtime), "--config", str(config), "serve", "--port", str(port)]
    connector = [sys.executable, str(launch_script), cloudflared, str(cloud_config), str(stable_token)]
    if sys.platform.startswith("linux"):
        paths = [config_home / "systemd/user" / name for name in SYSTEMD_NAMES]
        documents = [systemd_unit(origin, "Report publisher loopback origin"),
                     systemd_unit(connector, "Cloudflare Tunnel for reports",
                                  f"Requires={SYSTEMD_NAMES[0]}\nAfter={SYSTEMD_NAMES[0]}\n")]
    else:
        paths = [Path.home() / "Library/LaunchAgents" / f"{label}.plist" for label in LAUNCHD_LABELS]
        documents = [launch_agent(label, command) for label, command in zip(LAUNCHD_LABELS, (origin, connector))]

    with setup_lock(managed):
        for path in paths:
            if path.is_symlink() or (path.exists() and MANAGED.encode() not in path.read_bytes()):
                raise ValueError(f"A service already exists at {path}. Review it before installing.")

        previous = json.loads(state_file.read_text(encoding="utf-8")) if state_file.is_file() else {}
        if previous and previous["config"] != str(config):
            raise ValueError("This account already has a managed Tunnel for another publishing profile")
        if previous.get("port") != port and port_open(port):
            raise ValueError(f"Origin port {port} is already in use. Select a different port.")

        if sys.platform.startswith("linux"):
            start, stop, restore = systemd_actions([executable("systemctl"), "--user"], paths)
        else:
            start, stop, restore = launchd_actions(executable("launchctl"), f"gui/{os.getuid()}", paths)

        files = {stable_runtime: publisher.read_bytes(), stable_token: token + b"\n",
                 cloud_config: b"{}\n", launch_script: Path(__file__).with_name("connector.py").read_bytes(),
                 state_file: (json.dumps({"config": str(config), "port": port}) + "\n").encode("utf-8")}
        files.update(zip(paths, documents))
        backups = {path: path.read_bytes() if path.exists() else None for path in files}
        try:
            for path, data in files.items():
                write_private(path, data)
            start()
            wait_for_origin(port)
        except (OSError, ValueError) as exc:
            errors = []
            try:
                stop()
            except (OSError, ValueError):
                errors.append("stopping services")
            for path, content in backups.items():
                try:
                    if content is None:
                        path.unlink(missing_ok=True)
                    else:
                        write_private(path, content)
                except OSError:
                    errors.append("restoring " + path.name)
            try:
                restore()
            except (OSError, ValueError):
                errors.append("restoring services")
            if errors:
                raise ValueError(f"{exc}. Rollback could not finish ({', '.join(errors)}). Check your user services.") from exc
            raise ValueError(f"{exc}. Previous service setup was restored.") from exc
