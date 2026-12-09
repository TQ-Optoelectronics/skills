# Skill Lifecycle Marketplace

Distribute and maintain reusable skills across agent hosts. [繁體中文](README.md)

## Available Plugins

- **Media Transcripts** (`media-transcripts`) includes `extract-youtube-transcript` and `extract-video-transcript`.
- **Visual Reports** (`visual-reports`) includes `report-writing-policy`, `create-and-publish-report` and `publish-report`.
- **Marketplace Maintenance** (`marketplace-maintenance`) includes `skill-manager` for managing the catalog.
The generated catalog lists versions, descriptions, maintainer contact and license status. [Catalog](docs/catalog.md)

## Install and use

1. Get an intact copy of the marketplace folder. After publication, use the public repository's **Download ZIP** or the Release’s **Source code (zip)**. Public downloads are available in a browser. Account requirements for installation depend on the host.
2. With **Codex**, open the marketplace project in the ChatGPT desktop app in Work or Codex, restart as needed, and select **Skill Lifecycle Marketplace** in the Plugins Directory. Recent Codex CLI builds also offer install commands.
3. With **Claude Code**, enter the shell commands below or use `/plugin` to choose a marketplace and install the package.
4. Open a new session and ask “Use skill-manager to review this skill's version, dependencies and validation steps.” Codex can select `$skill-manager`. Claude Code can invoke `/marketplace-maintenance:skill-manager`.

```text
codex plugin marketplace add /path/to/skill-marketplace
codex plugin list --marketplace skill-lifecycle-marketplace --available --json
codex plugin add marketplace-maintenance@skill-lifecycle-marketplace

claude plugin marketplace add /path/to/skill-marketplace
claude plugin install marketplace-maintenance@skill-lifecycle-marketplace
claude plugin list
```

Replace the sample path with the actual folder. Quote paths containing spaces, including PowerShell paths. After publication, replace the path with the GitHub `organization/repository` shown in the catalog. ChatGPT web plugin access and individual Skill uploads depend on plan and workspace access. Enterprise admins can import an eligible marketplace from GitHub. [Installation guide](docs/install.md) · [Compatibility matrix](docs/compatibility.md)

## Update, roll back, or remove

Ask the agent to identify the current version by reading installed `references/lifecycle.json`. When a public Release exists, use it to check the latest published version. Refresh the catalog first, then update the installed packages you want. Newly listed plugins need a separate install unless an administrator's policy installs them. Reload the session after updates. To roll back, identify and install from a trusted previous release or checkout using the host instructions. [Commands and platform limits](docs/install.md)

## Feedback and contribution

Ask for an email draft or a contribution patch. Use the contact in the catalog. If you have a GitHub account, issues and PRs are also available once the repository is published. Review content, destination and attachments before sending. [Contributing](CONTRIBUTING.md) · [Private security reporting](SECURITY.md) · [License status](LICENSE-PENDING.md)

## Maintainers

Use Python 3.10+ and Git. Activate a virtual environment, then run:

```text
python -m pip install -r requirements.txt
python tools/marketplace.py generate
python tools/marketplace.py check
python -m unittest discover -s tests -v
python tools/marketplace.py package
```

[Verification](docs/verification.md) · [Architecture](docs/architecture.md) · [Release workflow](docs/release.md) · [Changelog](CHANGELOG.md)
