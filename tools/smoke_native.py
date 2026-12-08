"""Exercise native install, discovery, update and rollback in disposable local profiles."""
import argparse
import atexit
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading


project = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--codex", default=shutil.which("codex"), help="Codex executable")
parser.add_argument("--claude", default=shutil.which("claude"), help="Claude Code executable")
parser.add_argument("--schemas", required=True, type=Path, help="official Agent Plugins v1 JSON schema directory")
parser.add_argument("--candidate-dir", type=Path, help="optional private companion folder, used only in scratch")
args = parser.parse_args()
if not args.codex or not args.claude:
    parser.error("provide executable paths for both native clients")
fixture = tempfile.TemporaryDirectory(prefix="marketplace-native-")
atexit.register(fixture.cleanup)
scratch = Path(fixture.name).resolve()
repo = scratch / "marketplace"
home = scratch / "home"
home.mkdir()
(scratch / "codex").mkdir()
(scratch / "claude").mkdir()
empty = scratch / "client-cwd"
empty.mkdir()
market = json.loads((project / "marketplace.json").read_text(encoding="utf-8"))["name"]
plugin = "marketplace-maintenance"
selector = f"{plugin}@{market}"
skill_name = "skill-manager"
claude = str(Path(args.claude).resolve())
codex = str(Path(args.codex).resolve())
git_only = "https://marketplace-smoke.invalid/marketplace.git"
env = {k: os.environ[k] for k in ("PATH", "LANG", "LC_ALL", "SYSTEMROOT") if k in os.environ}
env.update(HOME=str(home), CODEX_HOME=str(scratch / "codex"), CLAUDE_CONFIG_DIR=str(scratch / "claude"),
           DISABLE_TELEMETRY="1", DISABLE_NONESSENTIAL_TRAFFIC="1", CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1",
           DISABLE_AUTOUPDATER="1", GIT_TERMINAL_PROMPT="0", GIT_CONFIG_NOSYSTEM="1",
           GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0=f"url.{repo.as_uri()}.insteadOf", GIT_CONFIG_VALUE_0=git_only,
           http_proxy="http://127.0.0.1:9", https_proxy="http://127.0.0.1:9",
           HTTP_PROXY="http://127.0.0.1:9", HTTPS_PROXY="http://127.0.0.1:9")
shutil.copytree(project, repo, ignore=shutil.ignore_patterns(".git", "__pycache__", "dist", ".venv", ".local"))


def run(*args, cwd=empty, silent=False):
    result = subprocess.run(args, cwd=cwd, env=env, text=True, encoding="utf-8",
                            capture_output=True, timeout=45)
    simple = " ".join(str(v).replace(str(scratch), "<sandbox>") for v in args[:4])
    assert result.returncode == 0, f"{simple}: {result.returncode}\n{result.stdout}\n{result.stderr}"
    if not silent:
        print(f"PASS {simple}", flush=True)
    return result.stdout


def load_version(folder, version):
    metadata = json.loads((Path(folder) / "skills" / skill_name / "references/lifecycle.json").read_text(encoding="utf-8"))
    assert metadata["plugin_version"] == version, metadata
    assert (Path(folder) / "skills" / skill_name / "references/lifecycle.md").is_file()


def codex_rpc():
    messages = [
        {"id": 1, "method": "initialize", "params": {"clientInfo": {"name": "marketplace_smoke", "title": "Marketplace smoke", "version": "1.0.0"}}},
        {"method": "initialized"},
        {"id": 2, "method": "skills/list", "params": {"cwds": [str(empty)], "forceReload": True}},
    ]
    with subprocess.Popen([codex, "app-server"], cwd=empty, env=env, text=True,
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                          encoding="utf-8") as proc:
        watchdog = threading.Timer(30, proc.kill)
        watchdog.daemon = True
        watchdog.start()
        assert proc.stdin is not None and proc.stdout is not None
        try:
            for message in messages:
                proc.stdin.write(json.dumps(message) + "\n")
            proc.stdin.flush()
            for line in proc.stdout:
                value = json.loads(line)
                if value.get("id") == 2:
                    assert "result" in value, value
                    assert skill_name in json.dumps(value), value
                    print("PASS Codex app-server skills/list sees installed skill-manager", flush=True)
                    return
        finally:
            watchdog.cancel()
            if proc.poll() is None:
                proc.terminate()
    raise AssertionError("skills/list did not respond")


def snapshot(version, extra=False):
    path = repo / "marketplace.json"
    config = json.loads(path.read_text(encoding="utf-8"))
    config["plugins"][plugin]["version"] = version
    if extra:
        config["plugins"][plugin]["skills"].append("fixture-added-skill")
        for package, name in ((plugin, "fixture-added-skill"), ("fixture-new-plugin", "fixture-new-skill")):
            folder = repo / "plugins" / package / "skills" / name
            folder.mkdir(parents=True)
            (folder / "SKILL.md").write_text(f"---\nname: {name}\ndescription: Offline native fixture.\n---\n\n"
                                            "# Fixture\n\nSee [lifecycle](references/lifecycle.md).\n")
        config["plugins"]["fixture-new-plugin"] = {"version": "0.1.0", "description": "Offline test package",
                                                    "category": "Productivity", "status": "active",
                                                    "release_review": "pending", "skills": ["fixture-new-skill"]}
    if args.candidate_dir and version == "0.1.0":
        private = args.candidate_dir.resolve()
        payload = json.loads((private / "candidate-entries.json").read_text(encoding="utf-8"))
        for name in payload:
            shutil.copytree(private / "candidates" / name, repo / "plugins" / name)
        config["plugins"].update(payload)
    path.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
    run(sys.executable, "tools/marketplace.py", "generate", cwd=repo)
    run(sys.executable, "tools/marketplace.py", "check", "--schemas", str(args.schemas.resolve()), cwd=repo)
    run("git", "add", "-A", cwd=repo)
    run("git", "-c", "user.name=Marketplace Test", "-c", "user.email=marketplace@example.invalid",
        "commit", "-m", f"Fixture {version}", cwd=repo)


run("git", "init", "-b", "main", cwd=repo)
snapshot("0.1.0")
run("git", "tag", "marketplace-v0.1.0", cwd=repo)
run(claude, "plugin", "validate", repo)
for folder in (repo / "plugins").iterdir():
    run(claude, "plugin", "validate", folder)
run(codex, "plugin", "marketplace", "add", git_only)
run(claude, "plugin", "marketplace", "add", git_only)
installed = json.loads(run(codex, "plugin", "add", selector, "--json"))
load_version(installed["installedPath"], "0.1.0")
codex_rpc()
run(claude, "plugin", "install", selector)
claude_entries = json.loads(run(claude, "plugin", "list", "--json"))
record = next(row for row in claude_entries if row["id"] == selector)
load_version(record["installPath"], "0.1.0")
details = run(claude, "plugin", "details", selector)
assert skill_name in details, details
print("PASS Claude plugin details sees installed skill-manager", flush=True)
if args.candidate_dir:
    candidate_config = args.candidate_dir / "candidate-entries.json"
    for name in json.loads(candidate_config.read_text(encoding="utf-8")):
        run(codex, "plugin", "add", f"{name}@{market}", "--json")
        run(claude, "plugin", "install", f"{name}@{market}")
        print(run(claude, "plugin", "details", f"{name}@{market}"))
snapshot("0.2.0", extra=True)
run(codex, "plugin", "marketplace", "upgrade", market)
found = json.loads(run(codex, "plugin", "list", "--marketplace", market, "--available", "--json"))
assert any(item["name"] == "fixture-new-plugin" and not item["installed"] for item in found["available"]), found
installed = json.loads(run(codex, "plugin", "add", selector, "--json"))
load_version(installed["installedPath"], "0.2.0")
assert (Path(installed["installedPath"]) / "skills/fixture-added-skill/SKILL.md").is_file()
run(claude, "plugin", "marketplace", "update", market)
run(claude, "plugin", "update", selector)
claude_entries = json.loads(run(claude, "plugin", "list", "--json"))
record = next(row for row in claude_entries if row["id"] == selector)
load_version(record["installPath"], "0.2.0")
assert "fixture-added-skill" in run(claude, "plugin", "details", selector)
assert not any(row["id"] == f"fixture-new-plugin@{market}" for row in claude_entries)
print("PASS Git refresh, explicit package update, new Skill present, new Plugin not auto-installed", flush=True)
run(codex, "plugin", "remove", selector)
run(codex, "plugin", "marketplace", "remove", market)
run(claude, "plugin", "uninstall", selector)
run(claude, "plugin", "marketplace", "remove", market)
pinned = scratch / "pinned"
run("git", "clone", "--branch", "marketplace-v0.1.0", str(repo), str(pinned))
run(codex, "plugin", "marketplace", "add", str(pinned))
run(claude, "plugin", "marketplace", "add", str(pinned))
load_version(json.loads(run(codex, "plugin", "add", selector, "--json"))["installedPath"], "0.1.0")
run(claude, "plugin", "install", selector)
record = next(row for row in json.loads(run(claude, "plugin", "list", "--json")) if row["id"] == selector)
load_version(record.get("readFromFolder") or record["installPath"], "0.1.0")
print("PASS rollback to historical release tag and embedded version", flush=True)
