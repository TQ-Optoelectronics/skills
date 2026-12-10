# Changelog

## Unreleased

Future changes are recorded here, with the associated plugin and any compatibility or migration impact.

## 0.5.0 · 2026-12-10

- Media Transcripts 0.3.0 adds Bilibili captions, multipart selection, and local speech recognition when captions are unavailable.
- Douyin retries Chromium without its sandbox only after a matching Linux startup diagnostic or when explicitly requested.
- Visual Reports 0.2.3 can reuse an existing static document root and sends a User-Agent for origin and public verification.

## 0.4.0 · 2026-12-10

- Media Transcripts 0.2.0 adds `extract-douyin-transcript`. The shared transcript workflow accepts a YouTube or Douyin URL or pasted share text and uses local speech recognition when Douyin captions are unavailable.
- Visual Reports 0.2.2 uses the shared video transcript workflow for both platforms.
- The Codex Desktop quick-start shows the shared workflow and the existing Git marketplace upgrade path.

## 0.3.1 · 2026-12-09

- Visual Reports 0.2.1 defaults to account-level Tunnel setup and installs a verified personal copy of cloudflared when needed.
- Connectors explicitly use HTTP/2 to reach Cloudflare. Confirm the full hostname-to-localhost route on first setup. Reapply existing managed services with the saved token after upgrading.

## 0.3.0 · 2026-12-09

- Visual Reports 0.2.0 remembers the personal site folder, HTTPS URL, default project and optional origin in a per-user JSON settings file.
- Cloudflare Tunnel is the default hosting setup. The opt-in installer creates a user-level service on Linux and a LaunchAgent on macOS, with a separate private token file.
- Existing publishing flags can override saved settings for a single report.

## 0.2.0 · 2026-12-09

- Add `media-transcripts` 0.1.0 with the original YouTube and video transcript Skills.
- Add `visual-reports` 0.1.0 with the original report-writing, creation and publishing workflows.
- Publishing uses a site root and HTTPS endpoint supplied by the user. Local report creation retains the evidence and visualization workflow.

## 0.1.0 · 2026-12-09

- `marketplace-maintenance` 0.1.0 adds the original `skill-manager` workflow.
- One config generates native marketplace manifests, Plugin manifests, embedded Skill lifecycle files and the public catalog.
- Local validation, inventory, deterministic ZIP packaging, release readiness and read-only CI are available.
