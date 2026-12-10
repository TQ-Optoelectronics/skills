"""Serve and publish standalone video reports."""
import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

KEY = r"[a-z0-9][a-z0-9._-]{0,79}"
ROUTE = re.compile(rf"/({KEY})/({KEY})/(?:index\.html)?")
LIMIT = 8_000_000
VERIFY_USER_AGENT = "Mozilla/5.0 (compatible; publish-report)"
SITE_FIELDS = ("root", "public_url", "project", "origin_url")


def page(root, project, slug):
    public = root / "public"
    if public.is_symlink():
        raise ValueError("Report path contains a symlink")
    document_root = root if root.is_dir() and not public.exists() else public
    target = document_root / project / slug / "index.html"
    if target.resolve() != target:
        raise ValueError("Report path contains a symlink")
    return target


def serve(root, port):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.respond(body=True)

        def do_HEAD(self):
            self.respond(body=False)

        def respond(self, body):
            path = urlsplit(self.path).path
            if path == "/":
                content = b"Video report origin\n"
                mime = "text/plain"
            elif match := ROUTE.fullmatch(path):
                try:
                    content = page(root, *match.groups()).read_bytes()
                except (OSError, ValueError):
                    self.send_error(404)
                    return
                mime = "text/html"
            else:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", mime + "; charset=utf-8")
            self.send_header("Content-Length", str(len(content)))
            self.send_header("Cache-Control", "no-cache")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            if body:
                self.wfile.write(content)

    with ThreadingHTTPServer(("127.0.0.1", port), Handler) as server:
        server.serve_forever()


def publish(args):
    target = page(args.root, args.project, args.slug)
    content = args.html.read_bytes()
    if len(content) >= LIMIT or not re.search(rb"<!doctype html>", content[:100], re.I):
        raise ValueError("Expected standalone HTML under 8 MB with an HTML doctype")
    content.decode("utf-8")
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as draft:
        pending = Path(draft.name)
        try:
            draft.write(content)
            draft.close()
            if args.replace:
                pending.replace(target)
            else:
                try:
                    os.link(pending, target)
                except FileExistsError:
                    with target.open("rb") as existing:
                        if existing.read(LIMIT + 1) != content:
                            raise
        finally:
            pending.unlink(missing_ok=True)
    path = f"/{args.project}/{args.slug}/"
    expected = hashlib.sha256(content).hexdigest()
    print(json.dumps({"file": str(target), "url": args.public_url + path, "sha256": expected}), flush=True)
    if args.verify:
        for base in (args.origin_url, args.public_url):
            request = Request(base + path, headers={"User-Agent": VERIFY_USER_AGENT})
            with urlopen(request, timeout=12) as response:
                if response.status != 200 or response.geturl() != base + path:
                    raise ValueError(f"Unexpected response from {base}")
                if hashlib.sha256(response.read(LIMIT + 1)).hexdigest() != expected:
                    raise ValueError(f"SHA-256 mismatch at {base}")


def key(value):
    if not re.fullmatch(KEY, value):
        raise argparse.ArgumentTypeError("Use lowercase ASCII letters, digits, dots, underscores or hyphens")
    return value


def site_url(value):
    try:
        parsed = urlsplit(value)
        port = parsed.port
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Invalid site URL") from exc
    if (parsed.scheme not in {"http", "https"} or not parsed.hostname or parsed.username is not None
            or parsed.path not in {"", "/"} or parsed.query or parsed.fragment or port == 0
            or any(char.isspace() for char in value)):
        raise argparse.ArgumentTypeError("Use an HTTP or HTTPS site root without credentials, path, query or fragment")
    return value.rstrip("/")


def config_directory():
    variable = "APPDATA" if os.name == "nt" else "XDG_CONFIG_HOME"
    configured = os.environ.get(variable)
    return Path(configured).expanduser() if configured else Path.home() / ".config"


def default_config():
    return config_directory() / "skill-lifecycle-marketplace" / "publish-report.json"


def read_settings(path):
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except (json.JSONDecodeError, UnicodeError) as exc:
        raise ValueError(f"Invalid JSON in {path}") from exc
    if not isinstance(raw, dict) or not raw.keys() <= set(SITE_FIELDS):
        raise ValueError(f"Unexpected setting in {path}")
    if any(not isinstance(value, str) or not value.strip() for value in raw.values()):
        raise ValueError(f"Publishing settings must be nonempty strings in {path}")
    if "root" in raw:
        raw["root"] = Path(raw["root"]).expanduser()
        if not raw["root"].is_absolute():
            raise ValueError(f"Use an absolute site root in {path}")
    for field in ("public_url", "origin_url"):
        if field in raw:
            raw[field] = site_url(raw[field])
    if "project" in raw:
        raw["project"] = key(raw["project"])
    return raw


def write_private(path, content, mode=0o600):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    handle = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
    pending = Path(handle.name)
    try:
        with handle:
            handle.write(content)
        if os.name != "nt":
            pending.chmod(mode)
        pending.replace(path)
    finally:
        pending.unlink(missing_ok=True)


def settings_contents(args):
    values = {field: str(getattr(args, field)) for field in SITE_FIELDS if getattr(args, field, None) is not None}
    return (json.dumps(values, indent=2) + "\n").encode("utf-8")


def save_settings(args):
    write_private(args.config, settings_contents(args))
    print(f"Saved publishing settings at {args.config}")


def tunnel_origin(origin_url, port):
    if origin_url:
        current = urlsplit(origin_url)
        if current.scheme != "http" or current.hostname not in {"127.0.0.1", "localhost"} or current.port is None:
            raise ValueError("Use an HTTP origin at localhost:<port> or 127.0.0.1:<port>")
        if port is None:
            port = current.port
    if port is None:
        port = 8000
    if not 1 <= port <= 65535:
        raise ValueError("Tunnel origin port must be between 1 and 65535")
    return f"http://127.0.0.1:{port}", port


def choose_tunnel_route(public_url, origin_url, port):
    if origin_url is None and port is None:
        example = f"{public_url} -> localhost:8000"
        if sys.stdin is None or not sys.stdin.isatty():
            raise ValueError(f"Confirm the Cloudflare route ({example}). Pass --port after confirmation or save --origin-url with configure.")
        try:
            answer = input(f"Cloudflare Tunnel route [{example}]: ").strip() or example
        except EOFError as exc:
            raise ValueError("Cloudflare Tunnel route confirmation canceled") from exc
        hostname, separator, local = answer.replace("→", "->", 1).partition("->")
        hostname, local = hostname.strip(), local.strip()
        if not separator or not hostname or not local:
            raise ValueError("Enter a route as https://your-hostname -> localhost:port")
        public_url = site_url(hostname if "://" in hostname else "https://" + hostname)
        if urlsplit(public_url).scheme != "https":
            raise ValueError("The published hostname requires HTTPS")
        origin_url = site_url(local if "://" in local else "http://" + local)
    origin, port = tunnel_origin(origin_url, port)
    return public_url, origin, port


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, help="site directory or existing static document root")
    parser.add_argument("--config", type=Path, default=default_config(), help="local publishing settings file")
    commands = parser.add_subparsers(dest="command", required=True)
    server = commands.add_parser("serve")
    server.add_argument("--port", type=int, default=8000)
    setup = commands.add_parser("configure", help="save personal publishing settings")
    tunnel = commands.add_parser("install-tunnel", help="install user-level origin and Cloudflare Tunnel services")
    tunnel.add_argument("--token-file", type=Path, help="local Tunnel token file (defaults to the saved token)")
    tunnel.add_argument("--port", type=int, help="confirmed loopback port; otherwise reuse the saved route or prompt")
    tunnel.add_argument("--update-cloudflared", action="store_true", help="refresh the account-local cloudflared binary")
    publisher = commands.add_parser("publish")
    publisher.add_argument("html", type=Path)
    publisher.add_argument("--slug", type=key, required=True)
    for command in (setup, publisher):
        command.add_argument("--project", type=key)
        command.add_argument("--public-url", type=site_url)
        command.add_argument("--origin-url", type=site_url)
    publisher.add_argument("--replace", action="store_true")
    publisher.add_argument("--verify", action=argparse.BooleanOptionalAction, default=None)
    args = parser.parse_args()
    try:
        args.config = args.config.expanduser().resolve()
        saved = read_settings(args.config)
        for field in SITE_FIELDS:
            if getattr(args, field, None) is None:
                setattr(args, field, saved.get(field))
        required = ("root",) if args.command == "serve" else ("root", "public_url", "project")
        missing = ["--" + field.replace("_", "-") for field in required if getattr(args, field) is None]
        if missing:
            parser.error(f"Missing {', '.join(missing)}. Supply the settings with configure first.")
        args.root = args.root.expanduser().resolve()
        if args.command == "serve":
            serve(args.root, args.port)
        elif urlsplit(args.public_url).scheme != "https":
            parser.error("--public-url requires HTTPS")
        elif args.command == "configure":
            save_settings(args)
        elif args.command == "install-tunnel":
            from tunnel import install_services

            if "root" not in saved or args.root != saved["root"].resolve():
                parser.error("Run configure with the site root before installing the Tunnel")
            args.public_url, args.origin_url, port = choose_tunnel_route(args.public_url, args.origin_url, args.port)
            install_services(config_directory().resolve(), default_config().parent.resolve() / "tunnel",
                             args.config, args.token_file, Path(__file__).resolve(), port,
                             settings_contents(args), update_cloudflared=args.update_cloudflared)
            print(f"Saved publishing settings at {args.config}")
            print(f"User services installed and origin ready. Check the connector and route {args.public_url} to {args.origin_url} in Cloudflare.")
        else:
            if args.verify is None:
                args.verify = "origin_url" in saved
            if args.verify and args.origin_url is None:
                parser.error("--verify requires --origin-url")
            publish(args)
    except (OSError, URLError, ValueError, argparse.ArgumentTypeError) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
