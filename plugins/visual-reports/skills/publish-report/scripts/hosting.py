"""Serve and publish standalone video reports."""
import argparse
import hashlib
import json
import os
import re
import tempfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import urlopen

KEY = r"[a-z0-9][a-z0-9._-]{0,79}"
ROUTE = re.compile(rf"/({KEY})/({KEY})/(?:index\.html)?")
LIMIT = 8_000_000


def page(root, project, slug):
    public = root / "public"
    target = public / project / slug / "index.html"
    if target.resolve() != target or public.resolve() != public:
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
            with urlopen(base + path, timeout=12) as response:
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True, help="site directory containing public/")
    commands = parser.add_subparsers(dest="command", required=True)
    server = commands.add_parser("serve")
    server.add_argument("--port", type=int, default=8000)
    publisher = commands.add_parser("publish")
    publisher.add_argument("html", type=Path)
    publisher.add_argument("--project", type=key, required=True)
    publisher.add_argument("--slug", type=key, required=True)
    publisher.add_argument("--public-url", required=True, type=site_url)
    publisher.add_argument("--origin-url", type=site_url)
    publisher.add_argument("--replace", action="store_true")
    publisher.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    args.root = args.root.resolve()
    try:
        if args.command == "serve":
            serve(args.root, args.port)
        else:
            if urlsplit(args.public_url).scheme != "https":
                parser.error("--public-url requires HTTPS")
            if args.verify and args.origin_url is None:
                parser.error("--verify requires --origin-url")
            publish(args)
    except (OSError, URLError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
