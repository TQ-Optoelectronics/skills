# Skill Lifecycle Marketplace

Distribute and maintain reusable skills across agent hosts. [繁體中文](README.md)

## Mac quick-start (Codex Desktop)

1. Download the [marketplace ZIP](https://github.com/TQ-Optoelectronics/skills/archive/refs/heads/master.zip) and double-click it in Finder to unzip it.
2. In the ChatGPT desktop app, switch to **Codex**. Next to **Projects** in the sidebar, click **+**, then choose **Local → Next**. In **Source folders**, add the extracted folder that contains `README.md`, `marketplace.json`, and `plugins`. Click **Create project**.
3. Quit the app with **⌘Q** and reopen it. Return to your local project and open **Plugins** from the sidebar. Choose **Skill Lifecycle Marketplace** in the marketplace picker, then click **Install** for both **media-transcripts** and **visual-reports**. Together they contain all five Skills.
4. Start a new chat from that project. Type `$extract-youtube-transcript`, select the Skill, and paste a YouTube link. For an illustrated report, select `$report-writing-policy`.

If the marketplace is missing, confirm the project points to the extracted root folder, then restart the app. [OpenAI's desktop marketplace guide](https://developers.openai.com/plugins/build/plugins#build-your-own-curated-plugin-list)

## Available Plugins

- **Media Transcripts** (`media-transcripts`) includes `extract-youtube-transcript` and `extract-video-transcript`.
- **Visual Reports** (`visual-reports`) includes `report-writing-policy`, `create-and-publish-report` and `publish-report`.
- **Marketplace Maintenance** (`marketplace-maintenance`) includes `skill-manager` for managing the catalog.

The generated catalog lists versions, descriptions, maintainer contact and license status. [Catalog](docs/catalog.md)

## Other platforms

For Codex CLI, Claude Code, or Enterprise workspaces, see the [installation guide](docs/install.md) and [compatibility matrix](docs/compatibility.md).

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
