# Skill Lifecycle Marketplace

Distribute and maintain reusable skills across agent hosts. [繁體中文](README.md)

## Mac quick-start (Codex Desktop)

1. In **Codex Desktop**, open **Plugins** from the sidebar and select the **Plugins** tab.
2. Click **Add → Add a marketplace** and enter these values.
   - **Source** `https://github.com/TQ-Optoelectronics/skills.git`
   - **Git ref** `master`
   - **Sparse paths** Leave blank.
3. Click **Add marketplace**. In the **Skill Lifecycle Marketplace** catalog, click **Install** for **media-transcripts** and **visual-reports**.
4. Start a new Codex chat. Paste a YouTube, Douyin, or Bilibili link or the full share text, and ask Codex to read and summarize the transcript. You can also select `$extract-video-transcript` explicitly. For an illustrated report, select `$report-writing-policy`.

### Update from GitHub

Open **Plugins → Settings → Marketplace** and click **Upgrade** next to **Skill Lifecycle Marketplace**. Codex fetches from `master` and updates installed plugins when a newer package version is available. Start a new chat to use the refreshed Skills. Install any newly listed plugin you want from the catalog.

## Available Plugins

- **Media Transcripts** (`media-transcripts`) includes the shared `extract-video-transcript` workflow and the source-specific `extract-youtube-transcript`, `extract-douyin-transcript`, and `extract-bilibili-transcript` Skills.
- **Visual Reports** (`visual-reports`) includes `report-writing-policy`, `create-and-publish-report` and `publish-report`.
- **Marketplace Maintenance** (`marketplace-maintenance`) includes `skill-manager` for managing the catalog.

The generated catalog lists versions, descriptions, maintainer contact and license status. [Catalog](docs/catalog.md)

## Other platforms

For Codex CLI, Claude Code, or Enterprise workspaces, see the [installation guide](docs/install.md) and [compatibility matrix](docs/compatibility.md).

## Update, roll back, or remove

Ask the agent to identify the current version by reading installed `references/lifecycle.json`. When a public Release exists, use it to check the latest published version. Refresh the catalog first, then update the installed packages you want. Newly listed plugins need a separate install unless an administrator's policy installs them. Reload the session after updates. For rollback, select a trusted previous release and follow the host instructions. [Commands and platform limits](docs/install.md)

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
