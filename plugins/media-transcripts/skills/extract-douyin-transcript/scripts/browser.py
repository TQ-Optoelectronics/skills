"""Locate and launch a Chromium browser in a temporary profile."""
from __future__ import annotations

import os
import platform
import shutil
import socket
import subprocess
from pathlib import Path

MAC_PATHS = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
]

WINDOWS_PATHS = [
    r"%ProgramFiles%\Google\Chrome\Application\chrome.exe",
    r"%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe",
    r"%LocalAppData%\Google\Chrome\Application\chrome.exe",
    r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe",
    r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe",
    r"%ProgramFiles%\BraveSoftware\Brave-Browser\Application\brave.exe",
]

LINUX_PATHS = [
    "/usr/bin/chromium",
    "/usr/bin/chromium-browser",
    "/usr/bin/google-chrome",
    "/usr/bin/google-chrome-stable",
    "/usr/bin/microsoft-edge",
    "/usr/bin/brave-browser",
    "/snap/bin/chromium",
]

LINUX_NAMES = ["chromium", "chromium-browser", "google-chrome", "google-chrome-stable",
               "microsoft-edge", "brave-browser"]


def candidates():
    """Yield plausible browser executables for this platform, best first."""
    override = os.environ.get("DOUYIN_BROWSER_PATH")
    if override:
        yield Path(override).expanduser()
    system = platform.system()
    if system == "Darwin":
        for item in MAC_PATHS:
            yield Path(item)
    elif system == "Windows":
        for item in WINDOWS_PATHS:
            yield Path(os.path.expandvars(item))
    else:
        for item in LINUX_PATHS:
            yield Path(item)
        for name in LINUX_NAMES:
            found = shutil.which(name)
            if found:
                yield Path(found)


def find(explicit=None):
    """Return the first usable browser executable, or None."""
    if explicit:
        path = Path(explicit).expanduser()
        return path if path.exists() else None
    for path in candidates():
        try:
            if path.is_file() and os.access(str(path), os.X_OK):
                return path
        except OSError:
            continue
    return None


def free_port():
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def launch(executable, port, profile, headless=True):
    """Start the browser with a loopback-only DevTools endpoint."""
    args = [str(executable)]
    if headless:
        args.append("--headless=new")
    args += [
        "--disable-dev-shm-usage",
        "--mute-audio",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-gpu",
        "--remote-debugging-address=127.0.0.1",
        f"--remote-debugging-port={port}",
        f"--user-data-dir={profile}",
        "--window-size=1440,900",
        "about:blank",
    ]
    environment = dict(os.environ)
    if platform.system() == "Linux" and not environment.get("DISPLAY") and not headless:
        environment.setdefault("DISPLAY", ":0")
    return subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            env=environment)


def stop(process, grace=8):
    """Terminate the browser, escalating only if it ignores the first signal."""
    if process is None:
        return
    try:
        process.terminate()
        process.wait(timeout=grace)
    except subprocess.TimeoutExpired:
        process.kill()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            pass
    except OSError:
        pass
