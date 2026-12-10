# 個人網站設定 / Personal hosting setup

## 1. Save the site once

On the hosting computer, choose a writable site directory, a personal HTTPS hostname, and a default project. For a managed site, choose a new site directory or create its `public/` folder. The publisher writes under `public/` for new sites and sites that already have that folder. Replace the example values with your own.

```text
python "<skill-dir>/scripts/hosting.py" --root "<absolute-site-root>" configure --public-url https://reports.example.org --project research
```

The settings file is `~/.config/skill-lifecycle-marketplace/publish-report.json` by default on macOS and Linux, or under `XDG_CONFIG_HOME` when set. On Windows, it is under `%APPDATA%\skill-lifecycle-marketplace`. These personal settings are separate from the installed plugin and survive updates. To select a different profile, use `--config <path>` before the subcommand. Run `configure` again to change defaults. Explicit flags on a publish command override them for that run.

## 2. Connect Cloudflare Tunnel

1. Choose your full route, for example `https://reports.example.org -> localhost:8000`. In the Cloudflare dashboard, select the remotely managed tunnel and add a **Published application** route with that hostname and **Service URL** `http://127.0.0.1:8000` (or the port you chose). On first setup the installer prompts for the full route in a terminal. Codex asks you for any missing route details and passes the confirmed port via `--port`, or saves the origin with `configure --origin-url`. Later runs reuse the saved route.
2. Save the connector token in a private text file on the hosting computer and provide only its file path to Codex or the command. Run the installer as the regular account that should host the reports. Treat a copied `sudo cloudflared service install …` command as Cloudflare setup information. Use a system-wide service only when you explicitly choose that scope. Rotate any token shared in chat before saving the replacement locally. [Rotate a Cloudflare Tunnel token](https://developers.cloudflare.com/tunnel/reference/tunnel-tokens/#rotate-a-token)

   ```text
   python "<skill-dir>/scripts/hosting.py" install-tunnel --token-file "<private-token-file>"
   ```

   If the route uses another loopback port, add `--port <port>`. With a custom profile, place `--config <path>` before `install-tunnel`. The installer saves the loopback origin and installs two account-level services. It reuses a compatible `cloudflared` or installs the official release in the current account's private Tunnel directory after SHA-256 verification. It sets `--protocol http2` for the connection from the connector to Cloudflare's edge. [Cloudflare transport reference](https://developers.cloudflare.com/tunnel/reference/run-parameters/#protocol) It copies the token to a separate private file and uses Cloudflare's `--token-file` option. The connector token authenticates the local connector. Your Cloudflare dashboard controls the published hostname and route. [Cloudflare setup guide](https://developers.cloudflare.com/tunnel/get-started/) · [Token-file reference](https://developers.cloudflare.com/tunnel/reference/run-parameters/#token-file)
3. Check the tunnel status in Cloudflare and use the publish command below to verify your site.

On **Linux**, the installer enables `skill-lifecycle-report-origin.service` and `skill-lifecycle-report-tunnel.service` through `systemctl --user`. A host administrator can enable lingering for the account if the host should serve reports with no login session. On **macOS**, it installs the `org.skill-lifecycle.report-origin` and `org.skill-lifecycle.report-tunnel` LaunchAgents for the logged-in user. It uses the account's existing Python runtime on both platforms. The installer manages one Tunnel per OS account. Rerun it with the same settings profile to change its port, token, or service configuration. After upgrading from Visual Reports 0.2.0, rerun `install-tunnel` in the same account to apply HTTP/2 to the running service. Omit `--token-file` to reuse the saved token, or supply the path to a rotated token. Add `--update-cloudflared` to install the latest verified binary in your account and restart the connector with that version. If the Linux user manager is unavailable from Codex, run the same installer from a normal terminal in the hosting account's login session.

### Existing static site

If you already have a static host and HTTPS route, save the server’s current document root, public hostname, and loopback origin. Keep the existing origin and tunnel services in place and skip `install-tunnel`.

```text
python "<skill-dir>/scripts/hosting.py" --root "<existing-document-root>" configure --public-url https://reports.example.org --origin-url http://127.0.0.1:61234 --project reports
```

An existing directory without a `public/` child serves as the document root. If it already contains `public/`, the publisher uses that child. The report file is `<document-root>/<project>/<slug>/index.html` and the public URL ends in `/<project>/<slug>/`. This setup also works with a static server on Windows.

## 3. Publish from the saved settings

```text
python "<skill-dir>/scripts/hosting.py" publish "<path>/index.html" --slug sample-report
```

A saved origin enables verification by default. The publisher compares SHA-256 at the local origin and the public HTTPS URL. Use `--verify` to require verification explicitly or `--no-verify` to write to the site without performing those checks. A running site can serve the file immediately even when verification is skipped. If verification fails, the file may already be on the host. Check the route before sharing the URL. The site filesystem must support hard links for a new report and atomic rename for replacement.
