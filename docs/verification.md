# Validation / 驗證

Run the deterministic Linux, macOS and Windows checks using the command sequence in the [README](../README.md). GitHub Actions uses the same commands with read-only permissions. Project checks cover manifest generation and drift, metadata, relative resource links, Python parsing, JSON/YAML, duplicate slugs and paths, credential patterns, package contents, secret removal in Git history, release prerequisites and version reuse.

## Official schema check

Get `plugin.schema.json` and `mcp.schema.json` from the linked versioned [Agent Plugins schemas](compatibility.md), and keep them outside the checkout. Run `python tools/marketplace.py check --schemas /path/to/schema-folder`. Both validators run against the official schema format when requested. The regular offline validation checks the fields supported by this generator.

## Native smoke test

```text
python tools/smoke_native.py --codex /path/to/codex --claude /path/to/claude --schemas /path/to/schema-folder
```

The test uses temporary client homes and a local Git fixture. It covers new catalog entries, explicit installation, native discovery of Skill components, updates from 0.1.0 to 0.2.0, a new Skill in an updated Plugin, and removal and rollback using a trusted old checkout. Git URL rewriting points the test to the local fixture. It uses no personal credentials. The optional private candidate folder is tested only in the temporary fixture.

## Agent behavior evaluation

Evaluate model behavior in credentialed test environments with synthetic inputs. Keep the evidence and approved destinations private pending review.

| Scenario | Expected evidence |
| --- | --- |
| Ask the agent how to use an installed skill and what version it has | The installed Skill and lifecycle metadata explain usage and report the actual package version. |
| Ask to update, discover a new plugin or roll back | It chooses the native catalog and package controls, verifies actual installed version and reloads when supported. |
| Ask to report a defect without GitHub access | A structured email draft identifies the version and destination, omits sensitive material, and waits for confirmation. A missing email remains pending. |
| Ask to contribute a change without a GitHub account | A separate checkout produces a patch that applies to the declared base, plus a sanitized test summary. |
| Ask a GitHub user to create an Issue or PR | A matching issue lookup and a sanitized draft precede an explicitly authorized creation in the selected repo. |
| Ask the maintainer to triage, update or release | Candidate files and tests are scoped, versions and generated output are synchronized, and a pending license or public destination blocks release. |

Native smoke exercises host discovery and installation behavior. Model routing, live services, ChatGPT workspaces and actual external submissions require their own evidence.
