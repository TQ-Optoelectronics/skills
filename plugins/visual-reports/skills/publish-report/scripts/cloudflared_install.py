"""Resolve cloudflared, bootstrapping a verified account-local binary if needed."""
import hashlib
import io
import json
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import tarfile
from urllib.request import Request, urlopen

from hosting import write_private


RELEASES = "https://api.github.com/repos/cloudflare/cloudflared/releases/latest"
DOWNLOADS = "https://github.com/cloudflare/cloudflared/releases/download"
USER_AGENT = "Publish-Report-User-Tunnel"
MAX_ASSET = 100_000_000


def supports_token_file(path):
    try:
        help_text = subprocess.run([str(path), "tunnel", "run", "--help"],
                                   capture_output=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return help_text.returncode == 0 and b"--token-file" in help_text.stdout + help_text.stderr


def asset_name():
    machine = platform.machine().lower()
    arch = {"x86_64": "amd64", "amd64": "amd64", "aarch64": "arm64", "arm64": "arm64",
            "armv7l": "arm", "i686": "386"}.get(machine)
    if sys.platform.startswith("linux") and arch:
        return f"cloudflared-linux-{arch}"
    if sys.platform == "darwin" and arch in {"amd64", "arm64"}:
        return f"cloudflared-darwin-{arch}.tgz"
    raise ValueError("Install a compatible cloudflared binary for this operating system and CPU")


def download_binary(user_bin):
    name = asset_name()
    request = Request(RELEASES, headers={"User-Agent": USER_AGENT, "Accept": "application/vnd.github+json"})
    with urlopen(request, timeout=15) as response:
        release = json.load(response)
    version = release.get("tag_name", "")
    if not re.fullmatch(r"[0-9]{4}\.[0-9]+\.[0-9]+", version):
        raise ValueError("Cloudflare release metadata did not contain an expected stable version")
    asset = next((item for item in release.get("assets", []) if item.get("name") == name), {})
    digest, size = asset.get("digest"), asset.get("size")
    url = f"{DOWNLOADS}/{version}/{name}"
    if (not isinstance(digest, str) or not re.fullmatch(r"sha256:[0-9a-f]{64}", digest)
            or type(size) is not int or not 0 < size <= MAX_ASSET or asset.get("browser_download_url") != url):
        raise ValueError(f"Cloudflare did not provide a verifiable release asset for {name}")
    with urlopen(Request(url, headers={"User-Agent": USER_AGENT}), timeout=30) as response:
        payload = response.read(size + 1)
    if len(payload) != size or hashlib.sha256(payload).hexdigest() != digest.removeprefix("sha256:"):
        raise ValueError("The Cloudflare release download failed SHA-256 verification")
    if name.endswith(".tgz"):
        try:
            with tarfile.open(fileobj=io.BytesIO(payload), mode="r:gz") as archive:
                member = next((item for item in archive if item.isfile()
                               and item.name in {"cloudflared", "./cloudflared"}), None)
                if member is None or not 0 < member.size <= MAX_ASSET:
                    raise ValueError("The Cloudflare release archive has no matching executable")
                with archive.extractfile(member) as binary:
                    payload = binary.read()
        except tarfile.TarError as exc:
            raise ValueError("Invalid Cloudflare release archive") from exc
    target = user_bin / f"{version}-{digest.removeprefix('sha256:')}" / "cloudflared"
    write_private(target, payload, mode=0o700)
    if not supports_token_file(target):
        raise ValueError("The verified cloudflared release does not run with --token-file on this host")
    print(f"Installed cloudflared {version} for this account.")
    return target


def resolve_cloudflared(managed, *, update=False):
    user_bin = managed / "bin"
    if update:
        return download_binary(user_bin)
    cached = [path for path in user_bin.glob("*/cloudflared")
              if re.fullmatch(r"[0-9]{4}\.[0-9]+\.[0-9]+-[0-9a-f]{64}", path.parent.name)]
    cached.sort(key=lambda path: tuple(map(int, path.parent.name.split("-")[0].split("."))), reverse=True)
    for path in cached:
        if supports_token_file(path):
            return path
    existing = shutil.which("cloudflared")
    if existing and supports_token_file(existing):
        return Path(existing).absolute()
    return download_binary(user_bin)
