"""Generate, validate and package the marketplace from its canonical config."""
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import tempfile
from urllib.parse import quote, unquote, urlsplit
import zipfile

import yaml


ROOT = Path(__file__).resolve().parents[1]
CONFIG = Path("marketplace.json")
SCHEMAS = "https://agent-plugins.org/schemas/1.0.0/"
NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
SEMVER = re.compile(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)")
PENDING_MARKERS = (b"TODO_" b"PUBLISH", b"REPLACE_" b"ME", b"YOUR_" b"ORG", b"YOUR_" b"REPOSITORY")
BRANCH = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9._/-]*")
EMAIL = re.compile(r"[A-Za-z0-9._+%-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
GITHUB = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,99}")
LINK = re.compile(r"!?\[[^\]\n]+\]\(([^()\n]+)\)")
FENCE = re.compile(r"^ {0,3}(```+|~~~+)")
PRIVATE_PATH = re.compile(
    rb"(?:/(?:home|Users)/[A-Za-z0-9_. -]+/|[A-Za-z]:\\Users\\[A-Za-z0-9_. -]+\\|"
    rb"/mnt/[a-z]/Users/[A-Za-z0-9_. -]+/)"
)
SECRET_RULES = {
    "private key": rb"-----BEGIN (?:RSA |OPENSSH |EC |DSA |PGP |ENCRYPTED )?PRIVATE KEY(?: BLOCK)?-----",
    "GitHub credential": rb"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})\b",
    "API credential": rb"\b(?:sk-(?:proj-|ant-)?[A-Za-z0-9_-]{24,}|xox[baprs]-[A-Za-z0-9-]{12,}|(?:AKIA|ASIA)[A-Z0-9]{16})\b",
    "assigned credential": rb'''(?im)\b(?:password|api[_-]?key|access[_-]?token|client[_-]?secret)\s*[:=]\s*["'][^"'\r\n$`{}]{12,}["']''',
    "URL credential": rb"https?://[^/\s:@]+:[^/\s@]+@",
}
STANDARD_IGNORES = {".git", ".venv", "__pycache__", ".pytest_cache", ".mypy_cache",
                    ".local", "dist", "build", "node_modules", ".DS_Store"}
PRIVATE_NAMES = {".codex", ".local", "private-review", "work", "outputs", ".venv", "__pycache__"}
PACKAGE_BINARIES = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".woff", ".woff2"}
RESERVED_NAMES = {"con", "prn", "aux", "nul", *(f"com{i}" for i in range(1, 10)),
                  *(f"lpt{i}" for i in range(1, 10))}


class Invalid(ValueError):
    """A project artifact failed validation."""


def require(condition, message):
    if not condition:
        raise Invalid(message)


def object_pairs(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"duplicate key {key!r}")
        result[key] = value
    return result


class UniqueKeysLoader(yaml.SafeLoader):
    pass


def yaml_mapping(loader, node):
    return object_pairs(loader.construct_pairs(node, deep=True))


UniqueKeysLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, yaml_mapping)


def json_read(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=object_pairs)


def dump(value):
    return json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n"


def write(path, data, mode=0o644):
    """Avoid replacing unchanged files; publish each changed file atomically."""
    if path.exists() and path.read_bytes() == data:
        if os.name != "nt" and path.stat().st_mode & 0o777 != mode:
            path.chmod(mode)
        return 0
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        temp = Path(handle.name)
        handle.write(data)
    try:
        if os.name != "nt":
            temp.chmod(mode)
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)
    return 1


def safe_path(relative):
    path = ROOT
    for part in Path(relative).parts:
        path /= part
        require(not path.is_symlink(), f"symlink is forbidden: {relative}")
    return path


def matches(pattern, value):
    return isinstance(value, str) and pattern.fullmatch(value) is not None


def one_line(value):
    return isinstance(value, str) and bool(value.strip()) and not any(
        char in value for char in "\n\r\0")


def keys(mapping, required, context, optional=()):
    require(isinstance(mapping, dict), f"{context} must be an object")
    require(set(required) <= mapping.keys(), f"{context}: missing {set(required) - mapping.keys()}")
    require(mapping.keys() <= set(required) | set(optional),
            f"{context}: unknown {mapping.keys() - (set(required) | set(optional))}")


def slug(value):
    return matches(NAME, value) and len(value) <= 64 and value not in RESERVED_NAMES


def repository_url(config):
    github = config["github"]
    if github["organization"] and github["repository"]:
        return f'https://github.com/{github["organization"]}/{github["repository"]}'
    return None


def validate_config(config):
    keys(config, ("name", "display_name", "description", "github", "maintainer", "license", "plugins"),
         "marketplace", ("license_policy",))
    require(slug(config["name"]), "invalid marketplace name")
    require(one_line(config["display_name"]), "invalid display_name")
    require(one_line(config["description"]), "invalid description")
    github = config["github"]
    keys(github, ("organization", "repository", "default_branch", "release_branch"), "github")
    for field in ("organization", "repository"):
        value = github[field]
        require(value is None or (matches(GITHUB, value) and not value.endswith(".git")),
                f"invalid github.{field}")
    for field in ("default_branch", "release_branch"):
        value = github[field]
        require(matches(BRANCH, value) and not value.endswith(("/", ".")) and ".." not in value
                and all(part and not part.startswith(".") and not part.endswith(".lock")
                        for part in value.split("/")), f"invalid github.{field}")
    maintainer = config["maintainer"]
    keys(maintainer, ("name", "email"), "maintainer")
    require(maintainer["name"] is None or one_line(maintainer["name"]), "invalid maintainer.name")
    require(maintainer["email"] is None or matches(EMAIL, maintainer["email"]), "invalid maintainer.email")
    require(config["license"] is None or one_line(config["license"]), "invalid license")
    license_policy = config.get("license_policy", "required")
    require(license_policy in ("required", "unlicensed"), "invalid license_policy")
    require(license_policy != "unlicensed" or config["license"] is None,
            "an unlicensed release cannot declare a license identifier")
    require(isinstance(config["plugins"], dict) and bool(config["plugins"]), "plugins must be nonempty")
    installed_names = set()
    for name, plugin in config["plugins"].items():
        require(slug(name), f"invalid plugin name: {name}")
        keys(plugin, ("version", "description", "category", "status", "release_review", "skills"), name,
             ("replacement", "openai", "claude", "mcp", "review_sha256"))
        require(matches(SEMVER, plugin["version"]), f"{name}: expected MAJOR.MINOR.PATCH")
        require(one_line(plugin["description"]) and one_line(plugin["category"]), f"{name}: description/category")
        require(plugin["status"] in ("active", "deprecated"), f"{name}: invalid status")
        require(plugin["release_review"] in ("pending", "approved"), f"{name}: invalid release_review")
        if "review_sha256" in plugin:
            require(matches(re.compile(r"[a-f0-9]{64}"), plugin["review_sha256"]), f"{name}: invalid review digest")
        if plugin["status"] == "deprecated":
            require(one_line(plugin.get("replacement")), f"{name}: deprecation requires migration notes")
        for host in ("openai", "claude"):
            overlay = plugin.get(host, {})
            require(isinstance(overlay, dict), f"{name}: {host} overlay must be an object")
            require(not (overlay.keys() & {"name", "version", "description", "author", "license",
                                           "repository", "homepage", "skills", "mcpServers"}),
                    f"{name}: identity, skills and MCP metadata are managed centrally")
        skills = plugin["skills"]
        require(isinstance(skills, list) and all(slug(skill) for skill in skills),
                f"{name}: invalid skills")
        require(len(set(skills)) == len(skills) and not (installed_names & set(skills)),
                f"{name}: duplicate skill name")
        require(type(plugin.get("mcp", False)) is bool, f"{name}: mcp must be boolean")
        require(skills or plugin.get("mcp"), f"{name}: plugin requires a skill or actual MCP configuration")
        installed_names.update(skills)


def mcp_overlay(base, plugin):
    path = safe_path(base / "mcp.json")
    require(path.is_file() == plugin.get("mcp", False), f"{base}: mcp flag and mcp.json disagree")
    if not path.is_file():
        return None
    raw = json_read(path)
    require(raw.get("$schema") == SCHEMAS + "mcp.schema.json", f"{base}: invalid MCP schema")
    servers = raw.get("mcpServers")
    require(isinstance(servers, dict) and bool(servers), f"{base}: no MCP servers")
    claude = {}
    for name, server in servers.items():
        require(isinstance(server, dict), f"{base}: invalid MCP server {name}")
        transport = server.get("type")
        if transport == "stdio":
            keys(server, ("type", "command"), name, ("args", "env"))
            require(one_line(server["command"]), f"{base}: empty command for {name}")
            args = server.get("args", [])
            env = server.get("env", {})
            require(isinstance(args, list) and all(isinstance(a, str) for a in args)
                    and isinstance(env, dict) and all(isinstance(v, str) for v in env.values()),
                    f"{base}: invalid args/env for {name}")
            require(not env.keys() & {"PLUGIN_ROOT", "PLUGIN_DATA", "CLAUDE_PLUGIN_ROOT", "CLAUDE_PLUGIN_DATA"},
                    f"{base}: reserved environment name in {name}")
        else:
            require(transport in ("streamable-http", "sse"), f"{base}: unknown MCP transport")
            keys(server, ("type", "url"), name, ("headers",))
            url = urlsplit(server["url"])
            require(url.scheme == "https" and url.hostname and not url.username, f"{base}: MCP requires HTTPS")
            headers = server.get("headers", {})
            require(isinstance(headers, dict) and all(isinstance(v, str) for v in headers.values()),
                    f"{base}: invalid MCP header values")
        # Preserve environment-based configuration without copying secret values.
        mapping = {"${PLUGIN_ROOT}": "${CLAUDE_PLUGIN_ROOT}", "${PLUGIN_DATA}": "${CLAUDE_PLUGIN_DATA}"}
        encoded = dump(server)
        for before, after in mapping.items():
            encoded = encoded.replace(before, after)
        claude[name] = json.loads(encoded)
        if transport == "streamable-http":
            claude[name]["type"] = "http"
    return {"mcpServers": claude}


def render(config):
    validate_config(config)
    repo = repository_url(config)
    maintainer = config["maintainer"]
    author = {key: value for key, value in maintainer.items() if value}
    owner = {"name": maintainer["name"] or "Pending maintainer"}
    if maintainer["email"]:
        owner["email"] = maintainer["email"]
    codex = {"name": config["name"], "interface": {"displayName": config["display_name"]}, "plugins": []}
    claude = {"name": config["name"], "description": config["description"], "owner": owner, "plugins": []}
    files = {}
    license_policy = config.get("license_policy", "required")
    license_display = config["license"] or ("Unlicensed / 未提供授權" if license_policy == "unlicensed"
                                           else "Pending / 待確認")
    catalog = ["# Plugin 和 Skill 清單 / Plugin and skill catalog", "",
               f'**{config["display_name"]}** (`{config["name"]}`)', "",
               f'**Repository** {repo or "Pending / 待設定"}', "",
               f'**Maintainer** {maintainer["name"] or "Pending / 待設定"}', "",
               f'**Email** {maintainer["email"] or "Pending / 待設定"}', "",
               f"**License** {license_display}", ""]
    lifecycle = safe_path(Path("docs/lifecycle.md")).read_text(encoding="utf-8")
    for name, plugin in sorted(config["plugins"].items()):
        base = Path("plugins") / name
        require(safe_path(base).is_dir(), f"missing package directory: {base}")
        version = plugin["version"]
        description = plugin["description"]
        if plugin["status"] == "deprecated":
            description = f'Deprecated. {description} Migration: {plugin["replacement"]}'
        common = {"name": name, "version": version, "description": description}
        if author:
            common["author"] = author
        if repo:
            common.update(repository=repo, homepage=repo)
        if config["license"]:
            common["license"] = config["license"]
        portable = {"$schema": SCHEMAS + "plugin.schema.json", **common}
        if plugin.get("openai"):
            portable["extensions"] = {"com.openai": plugin["openai"]}
        files[base / "plugin.json"] = dump(portable)
        files[base / ".claude-plugin/plugin.json"] = dump({**common, **plugin.get("claude", {})})
        mcp = mcp_overlay(base, plugin)
        if mcp is not None:
            files[base / ".mcp.json"] = dump(mcp)
        source = "./" + base.as_posix()
        codex["plugins"].append({"name": name, "source": {"source": "local", "path": source},
                                 "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
                                 "category": plugin["category"]})
        claude["plugins"].append({"name": name, "source": source, "description": description,
                                  "category": plugin["category"]})
        catalog += [f"## {name} · {version}", "", description, ""]
        for skill in sorted(plugin["skills"]):
            folder = base / "skills" / skill
            entry = folder / "SKILL.md"
            require(safe_path(entry).is_file(), f"missing skill: {entry}")
            skill_info, _ = skill_frontmatter(safe_path(entry))
            require(one_line(skill_info.get("description")), f"{entry}: description must be nonempty")
            ref = folder / "references"
            branch = quote(config["github"]["release_branch"], safe="/")
            entry_url = f"{repo}/blob/{branch}/{entry.as_posix()}" if repo else None
            metadata = {"skill": skill, "plugin": name, "plugin_version": version,
                        "marketplace": config["name"], "status": plugin["status"], "repository": repo,
                        "source_path": entry.as_posix(), "source_url": entry_url,
                        "maintainer": maintainer, "license": config["license"], "license_policy": license_policy,
                        "release_branch": config["github"]["release_branch"],
                        "tag_pattern": "marketplace-vMAJOR.MINOR.PATCH",
                        "issues_url": f"{repo}/issues" if repo else None,
                        "pull_requests_url": f"{repo}/pulls" if repo else None,
                        "releases_url": f"{repo}/releases" if repo else None}
            files[ref / "lifecycle.json"] = dump(metadata)
            files[ref / "lifecycle.md"] = lifecycle
            catalog.append(f'- [`{skill}`](../{entry.as_posix()}) — {skill_info["description"]}')
        catalog.append("")
    files[Path(".agents/plugins/marketplace.json")] = dump(codex)
    files[Path(".claude-plugin/marketplace.json")] = dump(claude)
    files[Path("docs/catalog.md")] = "\n".join(catalog).rstrip() + "\n"
    release_branch = quote(config["github"]["release_branch"], safe="/")
    download_url = f"{repo}/archive/refs/heads/{release_branch}.zip" if repo else None
    for name, label in (("README.md", "Marketplace ZIP"), ("README.en.md", "marketplace ZIP")):
        template = safe_path(Path("docs/templates") / (name + ".in")).read_text(encoding="utf-8")
        source_zip = f"[{label}]({download_url})" if download_url else label
        files[Path(name)] = (template.replace("{{display_name}}", config["display_name"])
                             .replace("{{source_zip}}", source_zip))
    return files


def generated_bytes(files):
    return [(safe_path(path), contents.encode("utf-8")) for path, contents in files.items()]


def generate(files):
    prepared = generated_bytes(files)
    print(f"Generated {len(prepared)} files ({sum(write(p, data) for p, data in prepared)} changed).")


def skill_frontmatter(path):
    parts = path.read_text(encoding="utf-8").splitlines()
    require(parts and parts[0] == "---" and "---" in parts[1:], f"{path}: missing YAML frontmatter")
    boundary = parts.index("---", 1)
    body = "\n".join(parts[boundary + 1:])
    raw = yaml.load("\n".join(parts[1:boundary]), Loader=UniqueKeysLoader)
    require(isinstance(raw, dict) and body.strip(), f"{path}: missing skill metadata or body")
    return raw, body


def skill_errors(entry):
    manifest, body = skill_frontmatter(entry)
    allowed = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
    rel = entry.relative_to(ROOT)
    if not manifest.keys() <= allowed:
        yield f"{rel}: unknown frontmatter key"
    if manifest.get("name") != entry.parent.name or not slug(manifest.get("name")):
        yield f"{rel}: invalid skill name or folder mismatch"
    description = manifest.get("description")
    if not one_line(description) or len(description) > 1024:
        yield f"{rel}: invalid description"
    for field, limit in (("compatibility", 500), ("license", 1024), ("allowed-tools", 4096)):
        if field in manifest and (not one_line(manifest[field]) or len(manifest[field]) > limit):
            yield f"{rel}: invalid {field}"
    if "metadata" in manifest and (not isinstance(manifest["metadata"], dict) or
                                   not all(isinstance(k, str) and isinstance(v, str)
                                           for k, v in manifest["metadata"].items())):
        yield f"{rel}: invalid metadata"
    if "references/lifecycle.md" not in body:
        yield f"{rel}: missing lifecycle entry point"


def markdown_errors(path, boundary):
    fenced = None
    for line in path.read_text(encoding="utf-8").splitlines():
        marker = FENCE.match(line)
        if marker:
            token = marker.group(1)
            if fenced is None:
                fenced = token
            elif token[0] == fenced[0] and len(token) >= len(fenced):
                fenced = None
            continue
        if fenced:
            continue
        for target in LINK.findall(line):
            target = target.split(" ", 1)[0] if not target.startswith("<") else target.split(">", 1)[0][1:]
            parsed = urlsplit(target)
            if parsed.scheme or parsed.netloc or not parsed.path:
                continue
            resolved = (path.parent / unquote(parsed.path)).resolve()
            label = path.relative_to(ROOT)
            if not resolved.is_relative_to(boundary) or not resolved.exists():
                yield f"{label}: missing or out-of-scope link {target}"


def file_safety(name, data, strict=False):
    label = str(name)
    path = PurePosixPath(label)
    if (set(path.parts) & (PRIVATE_NAMES | STANDARD_IGNORES) or path.name.lower() in
            {"credentials.json", "auth.json", "id_rsa", "id_ed25519"}
            or (path.name.startswith(".env") and path.name != ".env.example")
            or path.suffix.lower() in {".p12", ".pfx", ".key", ".pyc", ".sqlite", ".db"}):
        yield f"{label}: private, credential or generated file"
    for part in path.parts:
        if (any(char in part for char in '<>:"\\|?*') or part.endswith((" ", "."))
                or part.split(".")[0].lower() in RESERVED_NAMES):
            yield f"{label}: invalid Windows path"
            break
    for kind, pattern in SECRET_RULES.items():
        if re.search(pattern, data):
            yield f"{label}: possible {kind} (value redacted)"
    if PRIVATE_PATH.search(data):
        yield f"{label}: personal absolute path (value redacted)"
    if strict and any(re.search(rb"\b" + marker + rb"\b", data) for marker in PENDING_MARKERS):
        yield f"{label}: unresolved release placeholder"


def source_files(root=ROOT):
    for directory, dirs, files in os.walk(root, followlinks=False):
        base = Path(directory)
        for name in sorted(dirs):
            path = base / name
            if path.is_symlink():
                raise Invalid(f"symlink is forbidden: {path.relative_to(ROOT)}")
        dirs[:] = sorted(d for d in dirs if d not in STANDARD_IGNORES)
        for name in sorted(files):
            path = base / name
            if path.is_symlink():
                raise Invalid(f"symlink is forbidden: {path.relative_to(ROOT)}")
            if name not in STANDARD_IGNORES:
                yield path


def validation_errors(config, generated, schemas=None, strict=False):
    for path, data in generated_bytes(generated):
        if not path.is_file() or path.read_bytes() != data:
            yield f"stale or missing generated file: {path.relative_to(ROOT)} (run generate)"
    packages = safe_path(Path("plugins"))
    actual = {p.name for p in packages.iterdir() if p.is_dir()}
    if actual != config["plugins"].keys():
        yield f"package folders differ from config: {actual ^ config['plugins'].keys()}"
    if schemas is not None:
        from jsonschema import Draft202012Validator

        validators = {k: Draft202012Validator(json_read(schemas / f"{k}.schema.json"))
                      for k in ("plugin", "mcp")}
    paths_seen = set()
    for path in source_files():
        rel = path.relative_to(ROOT)
        path_key = rel.as_posix().casefold()
        if path_key in paths_seen:
            yield f"{rel}: case-insensitive file collision"
        paths_seen.add(path_key)
        data = path.read_bytes()
        yield from file_safety(rel.as_posix(), data, strict)
        suffix = path.suffix.lower()
        in_package = len(rel.parts) > 2 and rel.parts[0] == "plugins"
        try:
            if suffix == ".json":
                json_read(path)
            elif suffix in (".yaml", ".yml"):
                yaml.load(data.decode("utf-8"), Loader=UniqueKeysLoader)
            elif suffix == ".py":
                ast.parse(data, filename=str(rel))
            elif suffix == ".md":
                boundary = ROOT
                if in_package:
                    prefix = 4 if len(rel.parts) >= 5 and rel.parts[2] == "skills" else 2
                    boundary = ROOT.joinpath(*rel.parts[:prefix])
                if path.name == "SKILL.md" and in_package:
                    yield from skill_errors(path)
                yield from markdown_errors(path, boundary)
            if in_package:
                binary = b"\x00" in data
                if binary and suffix not in PACKAGE_BINARIES:
                    yield f"{rel}: binary asset requires manual review and scanner support"
        except (ValueError, SyntaxError, yaml.YAMLError) as exc:
            # Parser errors may include source excerpts containing credentials.
            detail = str(exc) if isinstance(exc, Invalid) else type(exc).__name__
            yield f"{rel}: {detail}"
    for name, plugin in config["plugins"].items():
        base = Path("plugins") / name
        skills = safe_path(base / "skills")
        installed = {p.name for p in skills.iterdir() if p.is_dir() and p.name not in STANDARD_IGNORES} if skills.exists() else set()
        if installed != set(plugin["skills"]):
            yield f"{base}: skill folders differ from config"
        if not plugin.get("mcp") and (ROOT / base / ".mcp.json").exists():
            yield f"{base}: stale Claude MCP overlay"
        for host, fields in (("openai", ("hooks", "apps")), ("claude", ("hooks", "agents", "commands", "lspServers"))):
            for field in fields:
                entries = plugin.get(host, {}).get(field)
                if entries is None:
                    continue
                for entry in entries if isinstance(entries, list) else [entries]:
                    if isinstance(entry, str):
                        child = (ROOT / base / entry).resolve()
                        if not entry.startswith("./") or not child.is_relative_to(ROOT / base) or not child.exists():
                            yield f"{base}: invalid {host}.{field} path"
        if schemas is not None:
            kinds = ("plugin", "mcp") if plugin.get("mcp") else ("plugin",)
            for kind in kinds:
                rel = base / f"{kind}.json"
                if (ROOT / rel).is_file():
                    for error in validators[kind].iter_errors(json_read(ROOT / rel)):
                        yield f"{rel}: official schema constraint {error.validator} at /{'/'.join(map(str, error.path))}"


def git(*args, allowed=(0,)):
    result = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, check=False)
    require(result.returncode in allowed, f"git {args[0]} failed (exit {result.returncode})")
    return result.stdout


def committed_payload(folder, revision):
    files = git("ls-tree", "-rz", revision, "--", folder.as_posix()).split(b"\0")
    payload = []
    for entry in filter(None, files):
        header, name = entry.split(b"\t", 1)
        mode, kind, object_id = header.split()
        require(kind == b"blob" and mode in (b"100644", b"100755"),
                f"{folder}: release package requires regular Git files")
        path = Path(name.decode("utf-8")).relative_to(folder)
        payload.append((path.as_posix(), git("cat-file", "blob", object_id.decode())))
    return payload


def package_payload(folder, revision=None, root_license=None):
    if revision:
        payload = committed_payload(folder, revision)
    else:
        absolute = ROOT / folder
        payload = [(path.relative_to(absolute).as_posix(), path.read_bytes()) for path in source_files(absolute)]
    if root_license is not None and all(name != "LICENSE" for name, _ in payload):
        payload.append(("LICENSE", root_license))
    return sorted(payload)


def review_digest(folder, root_license, revision=None):
    receipt = [(name, hashlib.sha256(data).hexdigest())
               for name, data in package_payload(folder, revision)]
    receipt.append(("<root-license>", hashlib.sha256(root_license).hexdigest()))
    return hashlib.sha256(dump(receipt).encode("utf-8")).hexdigest()


def history_errors():
    revisions = set(git("rev-list", "--all", "HEAD").splitlines())
    reviewed = set()
    for revision in sorted(revisions):
        listing = git("ls-tree", "-rz", revision.decode()).split(b"\0")
        for item in filter(None, listing):
            description, name = item.split(b"\t", 1)
            mode, kind, object_id = description.split()
            label = name.decode("utf-8", errors="replace")
            if mode == b"120000" or kind != b"blob":
                yield f"history {revision[:10].decode()} {label}: symlink or submodule"
                continue
            entry = (name, object_id)
            if entry in reviewed:
                continue
            reviewed.add(entry)
            for problem in file_safety(label, git("cat-file", "blob", object_id.decode())):
                yield f"history {revision[:10].decode()} {problem}"
        yield from file_safety(f"commit {revision[:10].decode()}", git("log", "-1", "--format=%B", revision.decode()))
    for ref in git("for-each-ref", "--format=%(objecttype) %(objectname)", "refs/tags").decode().splitlines():
        kind, object_id = ref.split()
        if kind == "tag":
            yield from file_safety(f"annotated tag {object_id[:10]}", git("cat-file", "tag", object_id))


def tag_errors(config, target_tag, revision):
    prefix = "marketplace-v"
    previous = [tag for tag in git("tag", "--list", prefix + "*").decode().splitlines()
                if matches(SEMVER, tag[len(prefix):])]

    def numbers(version):
        return tuple(map(int, version.split(".")))

    if target_tag:
        require(target_tag.startswith(prefix) and matches(SEMVER, target_tag[len(prefix):]),
                "release tag must be marketplace-vMAJOR.MINOR.PATCH")
        target_version = numbers(target_tag[len(prefix):])
        if any(numbers(tag[len(prefix):]) >= target_version for tag in previous):
            yield "release catalog tag must be unique and greater than prior catalog tags"
    for tag in previous:
        data = git("show", f"{tag}:{CONFIG.as_posix()}")
        former = json.loads(data, object_pairs_hook=object_pairs)["plugins"]
        for name, plugin in config["plugins"].items():
            if name not in former:
                continue
            current_version = numbers(plugin["version"])
            released_version = numbers(former[name]["version"])
            if current_version < released_version:
                yield f"{name}: version is older than a released version ({tag})"
            elif current_version == released_version:
                changed = git("diff", "--name-only", tag, revision, "--", f"plugins/{name}", "LICENSE")
                if changed:
                    yield f"{name}: changed package would reuse a released version ({tag})"


def release_license(config):
    path = safe_path(Path("LICENSE"))
    if config.get("license_policy") == "unlicensed":
        require(not path.exists(), "an unlicensed release cannot include a root LICENSE")
        return b""
    require(config["license"] and path.is_file(),
            "license is pending: supply an approved identifier and LICENSE text or explicitly choose --unlicensed")
    data = path.read_bytes()
    require(data.strip(), "license is pending: LICENSE must contain the approved text")
    return data


def readiness_errors(config, tag=None, revision=None):
    github = config["github"]
    for scope, fields in (("github", ("organization", "repository")), ("maintainer", ("name", "email"))):
        for field in fields:
            if config[scope][field] is None:
                yield f"{scope}.{field} is pending"
    email = config["maintainer"]["email"]
    if email and (email.rsplit("@", 1)[-1].lower() in {"example.com", "example.org", "example.net"}
                  or email.lower().endswith((".invalid", ".test", ".example", ".localhost"))):
        yield "maintainer.email uses a placeholder domain"
    try:
        license_data = release_license(config)
    except Invalid as exc:
        license_data = b""
        yield str(exc)
    for name, plugin in config["plugins"].items():
        if plugin["release_review"] != "approved":
            yield f"{name}: release review pending (source, rights, privacy and capabilities)"
    try:
        current = git("rev-parse", "--show-toplevel").decode().strip()
        if Path(current).resolve() != ROOT:
            yield "release needs its own Git repository"
            return
        if git("rev-parse", "--is-shallow-repository").strip() != b"false":
            yield "release requires full Git history"
            return
        if git("status", "--porcelain", "--untracked-files=all"):
            yield "release requires a clean worktree"
        branch = git("branch", "--show-current").decode().strip()
        if branch != github["release_branch"]:
            yield "release requires the configured release branch"
        revision = revision or git("rev-parse", "HEAD").decode().strip()
        committed = json.loads(git("show", f"{revision}:{CONFIG.as_posix()}"), object_pairs_hook=object_pairs)
        if committed != config:
            yield "marketplace settings differ from the committed release snapshot"
        if git("show", f"{revision}:LICENSE", allowed=(0, 128)) != license_data:
            yield "LICENSE differs from the committed release snapshot"
        for name, plugin in config["plugins"].items():
            if plugin["release_review"] == "approved":
                folder = Path("plugins") / name
                version_digest = review_digest(folder, license_data, revision)
                if review_digest(folder, license_data) != version_digest:
                    yield f"{name}: checked package differs from the committed release snapshot"
                if plugin.get("review_sha256") != version_digest:
                    yield f"{name}: recorded review does not match the committed package and license"
        yield from history_errors()
        yield from tag_errors(config, tag, revision)
    except (Invalid, FileNotFoundError) as exc:
        yield str(exc)


def check(config, generated, args, release=False, revision=None):
    errors = list(validation_errors(config, generated, getattr(args, "schemas", None), release))
    if release:
        errors.extend(readiness_errors(config, getattr(args, "tag", None), revision))
    if errors:
        for message in errors:
            print(f"- {message}", file=sys.stderr)
        raise Invalid(f"{len(errors)} issue(s) found")
    print("Release readiness passed." if release else "Marketplace validation passed.")


def archives(config, out, revision=None):
    out = out.resolve()
    require(not out.is_relative_to(ROOT) or out.is_relative_to(ROOT / "dist"),
            "package output inside this project must be under dist/")
    require(out != ROOT / "dist" or not (ROOT / "dist").is_symlink(), "dist must not be a symlink")
    root_license = git("show", f"{revision}:LICENSE") if revision and config["license"] else None
    entries = {}
    for plugin, info in sorted(config["plugins"].items()):
        base = Path("plugins") / plugin
        version = info["version"]
        entries[f"{plugin}-{version}-plugin.zip"] = (base, "")
        for name in info["skills"]:
            entries[f"{name}-{version}-skill.zip"] = (base / "skills" / name, name + "/")
    out.mkdir(parents=True, exist_ok=True)
    require(not any((out / n).exists() for n in [*entries, "SHA256SUMS"]),
            "use an empty output directory to avoid replacing existing artifacts")
    receipts = []
    with tempfile.TemporaryDirectory(dir=out) as temp:
        stage = Path(temp)
        for name, (folder, prefix) in entries.items():
            dest = stage / name
            with zipfile.ZipFile(dest, "w", compression=zipfile.ZIP_STORED) as zipped:
                for relative, data in package_payload(folder, revision, root_license):
                    record = zipfile.ZipInfo(prefix + relative, date_time=(1980, 1, 1, 0, 0, 0))
                    record.create_system = 3
                    record.external_attr = (0o100755 if relative.endswith(".sh") else 0o100644) << 16
                    zipped.writestr(record, data)
            receipts.append(f"{hashlib.sha256(dest.read_bytes()).hexdigest()}  {name}\n")
        (stage / "SHA256SUMS").write_bytes("".join(receipts).encode("ascii"))
        for path in stage.iterdir():
            path.rename(out / path.name)
    print(f"Wrote {len(entries)} ZIPs and SHA256SUMS to {out}.")


def configure(config, args):
    for field in ("name", "display_name", "description"):
        value = getattr(args, field)
        if value is not None:
            config[field] = value
    for field in ("organization", "repository", "default_branch", "release_branch"):
        value = getattr(args, field)
        if value is not None:
            config["github"][field] = value
    for field, value in (("name", args.maintainer), ("email", args.email)):
        if value is not None:
            config["maintainer"][field] = value
    license_target = safe_path(Path("LICENSE"))
    if args.unlicensed:
        require(args.license is None and args.license_file is None,
                "--unlicensed cannot be combined with --license or --license-file")
        require(not license_target.exists(), "review the existing LICENSE before switching to --unlicensed")
        config.update(license=None, license_policy="unlicensed")
    elif args.license is not None:
        config["license"] = args.license
        config.pop("license_policy", None)
    generated = render(config)
    license_data = None
    if args.license_file is not None:
        require(config["license"], "an approved --license identifier is required with --license-file")
        license_data = args.license_file.read_text(encoding="utf-8").encode("utf-8")
        require(license_data.strip(), "--license-file is empty")
        require(not license_target.exists() or license_target.read_bytes() == license_data,
                "LICENSE already exists with different content")
    if args.set_remote:
        repo = repository_url(config)
        require(repo is not None, "configure the GitHub organization and repository first")
        require(Path(git("rev-parse", "--show-toplevel").decode().strip()).resolve() == ROOT,
                "origin can only be added to this project's own repository")
        require(b"origin" not in git("remote").splitlines(), "origin already exists; inspect it first")
    target = safe_path(CONFIG)
    for path, _ in generated_bytes(generated):
        require(not path.exists() or path.is_file(), f"output path is not a file: {path}")
    if license_data is not None:
        write(license_target, license_data)
    write(target, dump(config).encode("utf-8"))
    generate(generated)
    if args.set_remote:
        git("remote", "add", "origin", repo + ".git")
        print("Configured local origin.")
    check(config, generated, args)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("generate")
    review = commands.add_parser("record-review", help="record maintainer approval of the current package and license")
    review.add_argument("plugin")
    for name in ("check", "readiness", "package", "configure"):
        cmd = commands.add_parser(name)
        cmd.add_argument("--schemas", type=Path, help="optional directory of official Agent Plugins v1 schemas")
        if name in ("package", "readiness"):
            cmd.add_argument("--tag", help="prospective unique catalog tag, marketplace-vMAJOR.MINOR.PATCH")
        if name == "package":
            cmd.add_argument("--out", type=Path, default=ROOT / "dist")
            cmd.add_argument("--release", action="store_true")
        if name == "configure":
            for field in ("name", "display-name", "description", "organization", "repository",
                          "maintainer", "email", "license", "default-branch", "release-branch"):
                cmd.add_argument("--" + field)
            cmd.add_argument("--license-file", type=Path, help="copy approved license text into LICENSE")
            cmd.add_argument("--unlicensed", action="store_true", help="record authorization to publish without a license")
            cmd.add_argument("--set-remote", action="store_true", help="add local origin only, with no network call")
    args = parser.parse_args()
    try:
        config = json_read(safe_path(CONFIG))
        if args.command == "configure":
            validate_config(config)
            configure(config, args)
            return 0
        generated = render(config)
        if args.command == "generate":
            generate(generated)
        elif args.command == "record-review":
            require(args.plugin in config["plugins"], "unknown plugin for review")
            license_data = release_license(config)
            check(config, generated, args)
            plugin = config["plugins"][args.plugin]
            plugin.update(release_review="approved",
                          review_sha256=review_digest(Path("plugins") / args.plugin, license_data))
            write(safe_path(CONFIG), dump(config).encode("utf-8"))
            print(f"Recorded approval for {args.plugin} and the current licensing decision.")
        else:
            revision = None
            if getattr(args, "release", False):
                require(args.tag is not None, "package --release requires the prospective --tag")
                revision = git("rev-parse", "HEAD").decode().strip()
            is_release = args.command == "readiness" or revision is not None
            check(config, generated, args, is_release, revision)
            if args.command == "package":
                archives(config, args.out, revision)
    except (Invalid, OSError, ValueError, yaml.YAMLError, KeyError, TypeError) as exc:
        if isinstance(exc, (json.JSONDecodeError, UnicodeError, yaml.YAMLError)):
            print(f"Invalid JSON, YAML or UTF-8 input ({type(exc).__name__}).", file=sys.stderr)
        else:
            print(exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
