"""Locate and launch a Chromium browser in a temporary profile."""
from __future__ import annotations

import os
import platform
import re
import shutil
import socket
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory, TemporaryFile

from cdp import CDPError, devtools_ws

SANDBOX_FALLBACKS = set()
SANDBOX_ERROR = re.compile(rb"no usable sandbox|failed to move to new namespace|zygote process exited prematurely", re.I)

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


def launch(executable, port, profile, headless=True, *, no_sandbox=False, stderr=None):
    """Start the browser with a loopback-only DevTools endpoint."""
    args = [str(executable)]
    if no_sandbox and platform.system() == "Linux":
        args.extend(["--no-sandbox", "--no-zygote"])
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
    return subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=stderr,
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


@contextmanager
def ready(executable, headless=True, no_sandbox=False):
    linux = platform.system() == "Linux"
    if no_sandbox and not linux:
        raise ValueError("--no-sandbox is only supported on Linux")
    fallback = no_sandbox or (linux and executable in SANDBOX_FALLBACKS)
    while True:
        with TemporaryDirectory(prefix="douyin-transcript-") as profile, TemporaryFile() as stderr:
            port = free_port()
            process = launch(executable, port, profile, headless=headless,
                             no_sandbox=fallback, stderr=stderr)
            try:
                timeout = 6 if linux and not fallback else 30
                endpoint = devtools_ws(port, process, timeout=timeout)
            except CDPError:
                stop(process)
                stderr.seek(0)
                if not linux or fallback or not SANDBOX_ERROR.search(stderr.read(65536)):
                    raise
                print("Chromium sandbox failed. Retrying with the sandbox disabled in a temporary profile.",
                      file=sys.stderr)
                fallback = True
            else:
                if fallback and not no_sandbox:
                    SANDBOX_FALLBACKS.add(executable)
                try:
                    yield endpoint
                finally:
                    stop(process)
                return
