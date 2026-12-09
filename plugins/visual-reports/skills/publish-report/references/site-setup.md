# 個人網站設定 / Personal hosting setup

## 1. Save the site once

On the hosting computer, choose a writable site directory, a personal HTTPS hostname, and a default project. The publisher creates `<site-root>/public/<project>/<slug>/index.html`. Replace the example values with your own.

```text
python "<skill-dir>/scripts/hosting.py" --root "<absolute-site-root>" configure --public-url https://reports.example.org --project research
```

The settings file is `~/.config/skill-lifecycle-marketplace/publish-report.json` by default on macOS and Linux, or under `XDG_CONFIG_HOME` when set. On Windows, it is under `%APPDATA%\skill-lifecycle-marketplace`. These personal settings are separate from the installed plugin and survive updates. To select a different profile, use `--config <path>` before the subcommand. Run `configure` again to change defaults. Explicit flags on a publish command override them for that run.

## 2. Connect Cloudflare Tunnel

1. Install [cloudflared](https://developers.cloudflare.com/tunnel/setup/) 2025.4.0 or newer on the hosting computer. In the Cloudflare dashboard, choose a remotely managed tunnel. Under **Routes**, add a **Published application** route for your chosen hostname. Point the **Service URL** to `http://127.0.0.1:8000` by default, or use your chosen free port.
2. Save the connector token in a private text file on the hosting computer and provide only its file path to Codex or the command. Run the installer in the OS account that should host the reports.

   ```text
   python "<skill-dir>/scripts/hosting.py" install-tunnel --token-file "<private-token-file>"
   ```

   If the route uses another loopback port, add `--port <port>`. With a custom profile, place `--config <path>` before `install-tunnel`. The installer saves the loopback origin and installs two account-level services. It copies the token to a separate private file and uses Cloudflare's `--token-file` option. The connector token authenticates the local connector. Your Cloudflare dashboard controls the published hostname and route. [Cloudflare setup guide](https://developers.cloudflare.com/tunnel/get-started/) · [Token-file reference](https://developers.cloudflare.com/tunnel/reference/run-parameters/#token-file)
3. Check the tunnel status in Cloudflare and use the publish command below to verify your site.

On **Linux**, the installer enables `skill-lifecycle-report-origin.service` and `skill-lifecycle-report-tunnel.service` through `systemctl --user`. A host administrator can enable lingering for the account if the host should serve reports with no login session. On **macOS**, it installs the `org.skill-lifecycle.report-origin` and `org.skill-lifecycle.report-tunnel` LaunchAgents for the logged-in user. It uses the account's existing Python runtime on both platforms. The installer manages one Tunnel per OS account. Rerun it with the same settings profile to change its port, token, or service configuration.

### Existing static site

You can use an existing HTTPS static host and point its document root to `<site-root>/public`. Configure the server's origin URL with `configure --origin-url <url>` to enable verification. For a manually run loopback origin, use `python "<skill-dir>/scripts/hosting.py" serve --port 8000`. A custom static host is also supported on Windows.

## 3. Publish from the saved settings

```text
python "<skill-dir>/scripts/hosting.py" publish "<path>/index.html" --slug sample-report
```

A saved origin enables verification by default. The publisher compares SHA-256 at the local origin and the public HTTPS URL. Use `--verify` to require verification explicitly or `--no-verify` to write to the site without performing those checks. A running site can serve the file immediately even when verification is skipped. If verification fails, the file may already be on the host. Check the route before sharing the URL. The site filesystem must support hard links for a new report and atomic rename for replacement.
