"""Read local skill roots into a private inventory without executing skill content."""
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import re
import sys

import yaml

from marketplace import ROOT, SECRET_RULES, PRIVATE_PATH, skill_frontmatter, write


EXCLUDED = {".git", ".venv", "venv", "node_modules", "__pycache__", "dist", ".cache",
            ".local", "work", "outputs", "private-review"}
CODE_AND_DOC = {".md", ".txt", ".py", ".json", ".yaml", ".yml", ".sh", ".mjs", ".js",
                ".ts", ".html", ".svg", ".toml", ".ps1", ".css", ".xml", ".ini"}
TOOLS = re.compile(r"\b(?:yt-dlp|ffmpeg|whisper|deno|node|npm|playwright|chromium|cloudflared|systemctl|"
                   r"journalctl|curl|git|gh|rg|python3|powershell|MCP|Docker|kubectl)\b", re.I)


def discover(base, filename="SKILL.md", follow=False):
    if not base.is_dir():
        return
    visited = set()
    for directory, dirs, files in os.walk(base, followlinks=follow):
        path = Path(directory)
        inode = path.resolve()
        if inode in visited:
            dirs.clear()
            continue
        visited.add(inode)
        dirs[:] = sorted(d for d in dirs if d not in EXCLUDED)
        if filename in files:
            yield path / filename


def project_sources(search_root):
    if not search_root.is_dir():
        return
    for directory, dirs, _ in os.walk(search_root, followlinks=False):
        path = Path(directory)
        dirs[:] = sorted(d for d in dirs if d not in EXCLUDED and not d.startswith("."))
        for parent in (".agents", ".codex"):
            candidate = path / parent / "skills"
            if candidate.is_dir():
                yield "project" if parent == ".agents" else "project-legacy", candidate


def provenance(entry, base, scope):
    candidates = [entry.parent]
    if scope in {"plugin-cache", "marketplace-cache"}:
        candidates.extend(parent for parent in entry.parents if parent.is_relative_to(base))
    for location in candidates:
        for rel in ("plugin.json", ".codex-plugin/plugin.json", ".claude-plugin/plugin.json"):
            field = location / rel
            if not field.is_file():
                continue
            try:
                manifest = json.loads(field.read_text(encoding="utf-8"))
            except (ValueError, OSError):
                continue
            return location, {key: manifest.get(key) for key in ("name", "version", "author", "license", "repository")}
    return entry.parent, {}


def classify(scope, flags):
    if scope in {"system", "attachment-system", "plugin-cache", "marketplace-cache"}:
        return 5, "Already distributed via upstream system or plugin; rights/name are based on local evidence"
    if flags:
        return 7, "Independent ownership/privacy review needed; automated hints present"
    return 6, "Authorship and permission to redistribute unconfirmed"


def inventory_entry(entry, base, scope, configured_plugins, reviews):
    problems = []
    try:
        meta, body = skill_frontmatter(entry)
    except (OSError, ValueError, yaml.YAMLError):
        meta, body = {}, ""
        problems.append("frontmatter unreadable or invalid")
    name = meta.get("name") or entry.parent.name
    plugin_base, plugin = provenance(entry, base, scope)
    if scope in {"plugin-cache", "marketplace-cache"} and plugin:
        plugin.setdefault("cache_hint", plugin_base.name)
    files, flags, dependencies = [], set(), set()
    tool_hints = {match.group(0).lower() for match in TOOLS.finditer(body)}
    for directory, dirs, filenames in os.walk(entry.parent):
        dirs[:] = sorted(d for d in dirs if d not in EXCLUDED)
        for filename in sorted(filenames):
            file = Path(directory) / filename
            rel = file.relative_to(entry.parent).as_posix()
            files.append(rel)
            if file.is_symlink():
                flags.add("symlink")
                continue
            if file.suffix.lower() not in CODE_AND_DOC or file.stat().st_size > 2_000_000:
                if file.suffix.lower() in {".p12", ".key", ".zip", ".sqlite", ".pfx"}:
                    flags.add("credential/archive asset")
                continue
            try:
                data = file.read_bytes()
            except OSError:
                problems.append(f"unreadable: {rel}")
                continue
            if PRIVATE_PATH.search(data):
                flags.add("personal absolute path")
            for kind, pattern in SECRET_RULES.items():
                if re.search(pattern, data):
                    flags.add(f"possible {kind}")
            if file.suffix == ".py":
                try:
                    tree = ast.parse(data)
                    for node in ast.walk(tree):
                        if isinstance(node, ast.Import):
                            dependencies.update(alias.name.split(".")[0] for alias in node.names)
                        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
                            dependencies.add(node.module.split(".")[0])
                except (UnicodeError, SyntaxError):
                    problems.append(f"Python parse failed: {rel}")
            tool_hints.update(hit.group(0).lower() for hit in TOOLS.finditer(data.decode("utf-8", "replace")))
    licenses = sorted(str(path) for parent in {entry.parent, plugin_base}
                      for path in parent.iterdir() if path.is_file()
                      and path.name.lower().split(".")[0] in {"license", "licence", "copying", "notice"})
    reviewed = reviews.get(name) if scope == "attachment" else None
    if reviewed:
        flags.update(reviewed.get("sensitive_indicators", []))
        classification, reason = reviewed["classification"], reviewed["reason"]
    else:
        classification, reason = classify(scope, flags)
    enabled = configured_plugins.get(plugin.get("name")) if scope == "plugin-cache" else None
    return {
        "name": name, "description": str(meta.get("description", "")), "scope": scope,
        "path": str(entry.absolute()), "resolved_path": str(entry.resolve()),
        "entry_sha256": hashlib.sha256(entry.read_bytes()).hexdigest(),
        "author": meta.get("metadata", {}).get("author") if isinstance(meta.get("metadata"), dict) else None,
        "version": (meta.get("metadata", {}).get("version") if
                    isinstance(meta.get("metadata"), dict) else None) or plugin.get("version"),
        "license": meta.get("license") or plugin.get("license"), "license_files": licenses,
        "files": files, "nonstdlib_or_local_python_imports": sorted(dependencies - sys.stdlib_module_names),
        "tool_hints": sorted(tool_hints), "compatibility_declared": meta.get("compatibility"),
        "portability": ("Review platform tooling" if tool_hints or flags else "Instruction-only candidate; host behavior unverified"),
        "plugin_metadata": plugin, "configured_enabled_hint": enabled,
        "custom": "unconfirmed, likely user-supplied" if scope == "attachment" else "unconfirmed",
        "publishable_now": False, "classification": classification, "classification_reason": reason,
        "cleanup_or_review_needed": classification != 5, "sensitive_indicators": sorted(flags), "notes": problems,
    }


def sources(args):
    codex = args.codex_home.expanduser()
    home = Path.home()
    roots = [("user", home / ".agents/skills"), ("user-legacy", codex / "skills"),
             ("system", codex / "skills/.system"), ("admin", Path("/etc/codex/skills")),
             ("plugin-cache", codex / "plugins/cache"),
             ("marketplace-cache", codex / ".tmp/plugins/plugins"),
             ("marketplace-cache", codex / ".tmp/bundled-marketplaces"),
             ("marketplace-cache", codex / ".tmp/marketplaces")]
    for project in args.project:
        roots.extend(project_sources(project.expanduser().resolve()))
    cwd = Path.cwd().resolve()
    # Include the actual working-directory ancestry through the nearest repository root.
    for directory in (cwd, *cwd.parents):
        for folder in (".agents", ".codex"):
            roots.append(("project" if folder == ".agents" else "project-legacy", directory / folder / "skills"))
        if (directory / ".git").exists():
            break
    for attachment in args.attachments:
        attachment = attachment.expanduser().resolve()
        roots.extend([("attachment", attachment), ("attachment-system", attachment / ".system")])
    return list(dict.fromkeys(roots))


def enabled_plugins(codex_home):
    config = codex_home / "config.toml"
    if not config.is_file():
        return {}
    # Read only simple enabled statuses; avoid exporting the actual config or its credential values.
    values = {}
    name = None
    for line in config.read_text(encoding="utf-8").splitlines():
        section = re.fullmatch(r'\[plugins\."([^"@]+)@[^"]+"\]', line.strip())
        if line.lstrip().startswith("["):
            name = section.group(1) if section else None
        enabled = re.fullmatch(r"enabled\s*=\s*(true|false)\s*", line.strip())
        if name and enabled:
            values[name] = enabled.group(1) == "true"
    return values


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--codex-home", type=Path,
                        default=Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")))
    parser.add_argument("--project", action="append", type=Path, default=[])
    parser.add_argument("--attachments", action="append", type=Path, default=[])
    parser.add_argument("--reviews", type=Path, help="private JSON classifications keyed by attachment skill name")
    parser.add_argument("--out", type=Path, required=True, help="private JSON report outside this repository")
    args = parser.parse_args()
    destination = args.out.resolve()
    if destination.is_relative_to(ROOT):
        parser.error("--out must be outside the publishable repository")
    configured = enabled_plugins(args.codex_home.expanduser())
    reviews = json.loads(args.reviews.read_text(encoding="utf-8")) if args.reviews else {}
    seen, rows, scans = set(), [], []
    for scope, base in sources(args):
        count = 0
        for entry in discover(base, follow=scope in {"user", "user-legacy", "admin", "project", "project-legacy"}):
            if scope in {"user-legacy", "attachment"} and ".system" in entry.relative_to(base).parts:
                continue
            key = str(entry.absolute())
            if key in seen:
                continue
            seen.add(key)
            rows.append(inventory_entry(entry, base, scope, configured, reviews))
            count += 1
        scans.append({"scope": scope, "path": str(base), "exists": base.is_dir(), "entries_added": count})
    report = {"roots": scans, "entries": sorted(rows, key=lambda row: (row["scope"], row["path"])),
              "limitations": ["Filesystem discovery only. Cache entries may be inactive or mirrored.",
                              "Remote and workspace-managed skills are visible only if cached locally.",
                              "Static analysis supplies dependency and sensitivity hints. No scripts were run.",
                              "Authorship, legal rights and release eligibility require maintainer review."]}
    write(destination, (json.dumps(report, ensure_ascii=False, indent=2) + "\n").encode("utf-8"), mode=0o600)
    print(f"Indexed {len(rows)} skill copies across {len(scans)} surveyed roots.")


if __name__ == "__main__":
    main()
