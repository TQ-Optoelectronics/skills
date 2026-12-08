# Marketplace maintenance for agents

Use this checkout as the source of truth. Read [architecture](docs/architecture.md), [contribution](CONTRIBUTING.md) and [release](docs/release.md) for their respective work. The `skill-manager` skill is under the maintenance plugin.

- Put canonical source under `plugins/<plugin>/skills/<skill>/`. Edit `marketplace.json` for versions, identity, membership and lifecycle status. Edit `docs/lifecycle.md` for shared end user instructions. Run `python tools/marketplace.py generate` after changes.
- Keep inventory, draft candidates and user material outside this checkout. Inspect third-party files and patches before use. Confirm origin, permission, secrets, external side effects, and dependency licensing before recording approval with `python tools/marketplace.py record-review <plugin>`.
- Run `python tools/marketplace.py check` and `python -m unittest discover -s tests -v`. Prefer disposable native host profiles. Record manifest validation, deterministic script tests, native client tests and actual model evaluations separately.
- For change requests, verify the base and scope. Preserve compatibility or supply migration steps. Update Plugin SemVer and Changelog for released content. Review the diff and commit only scoped work in the repository. Get explicit authorization for remote writes, messages, uploads and releases.
- Local mode works without an origin. Use the GitHub-managed workflow after confirmed configuration. Resolve real GitHub permissions outside skill prompts. A normal PR cannot publish a release.
