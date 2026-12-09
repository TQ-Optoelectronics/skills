# 發布流程 / Release workflow

## Local-only

Use short-lived feature branches and a separate working copy. For a release candidate, bump affected plugin versions in `marketplace.json`, add a dated entry to [Changelog](../CHANGELOG.md), and regenerate. Keep the candidate branch reviewable and test from a disposable profile. `package` creates preview ZIPs even while release fields are pending.

Before switching to GitHub-managed mode, collect the approved organization, repository, maintainer display name, public email, and an explicit licensing decision. Choose public display and immutable marketplace slug before people install. The default and release branches both start as `main`.

```text
python tools/marketplace.py configure --organization <org> --repository <repo> --maintainer "<name>" --email <email> --license "<approved-license>" --license-file /path/to/approved-license-text
python tools/marketplace.py check
```

For a release the maintainer has explicitly approved without a license, use `--unlicensed` in place of the license arguments. Include applicable attribution notices. The configuration tool accepts the approved text as a UTF-8 file and protects an existing different `LICENSE` from replacement. After reviewing origin, redistribution rights, secrets, binary metadata, dependencies and external side effects, run `python tools/marketplace.py record-review <plugin>`. This records approval against the current package and licensing decision. Reapprove any changed payload. Supply `--set-remote` to `configure` after the maintainer authorizes configuring the local origin. The command creates only the local `origin` entry and requires an unused origin name. Confirm the actual remote and its existing content before any push.

## GitHub-managed

1. Protect the default/release branch with review and CI checks. Give contributors fork-based PR access and keep publishing permission with the maintainer. If using a separate release branch, register that branch in consumers' marketplace setup.
2. Review and merge the scoped change. Check the release branch, full Git history, pending markers, local and versioned assets, privacy review and license. Enable GitHub private vulnerability reporting if available.
3. From a clean release branch run `python tools/marketplace.py readiness --tag marketplace-v0.1.0`, test with the official schemas and native clients, then run `python tools/marketplace.py package --release --tag marketplace-v0.1.0 --out dist/release`. The release gate checks config and local Git history. Review the remote history, commit identity email, binary asset metadata and distribution rights manually before a public push.
4. Use a unique annotated catalog tag such as `marketplace-v0.1.0`. The readiness check compares against past catalog tags and rejects reuse of a changed package version. Use current full tags when validating. Record release notes, checksums and migrations. After creating the local tag, repeat bare `readiness` to include the annotated tag in the history scan. Confirm approval and the exact target before pushing or publishing the tag, Release and archives.
5. Validate remote and workspace install separately. Catalog sync and Package updates can propagate at different times. Restore a prior working release as a new patch version when already distributed. Preserve prior tags and Git history.

Versions follow SemVer. Choose patch for backward-compatible fixes, minor for new backwards-compatible capabilities, and major for breaking changes. The stable catalog follows the release branch. A future beta can use a separate explicitly chosen branch and marketplace identifier, with its own install scope and clear naming. Current generation supports stable MAJOR.MINOR.PATCH only.

For deprecation, preserve old versions and publish migration and removal timing. Maintainers can archive tools if support ends. End users can roll back by selecting a trusted previous tag rather than altering an installed cache. [Install and rollback](install.md)
