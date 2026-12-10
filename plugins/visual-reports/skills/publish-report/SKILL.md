---
name: publish-report
description: 使用個人已設定的 HTTPS 網址發佈單檔 HTML 報告並核對 SHA-256。初次設定時，預設使用管理者提供的 Cloudflare Tunnel；也可沿用現有靜態網站。
compatibility: Python 3.10+ and a writable site root. Cloudflare setup uses a Linux systemd user manager or a macOS login session. It can install cloudflared in the current user's own directory. Other hosts can use an existing static site.
---

# 發佈與分享 HTML 報告

1. 使用者明確要求公開或取得可分享網址時，確認 HTML、目的地、slug 與覆寫意圖。字幕、媒體、草稿和私密附件留在網站目錄之外。保存的網址可重用，每次仍依當次指定的分享範圍執行。
2. 優先重用個人設定。缺少設定時，只詢問缺少的站點資料夾、公開 HTTPS 根網址與預設 project。Cloudflare 首次設定時，先詢問並確認完整路由，例如 `https://reports.example.org -> localhost:8000`，再以 `configure --origin-url` 儲存，或將確認的 port 傳給 `install-tunnel --port`。沿用現有設定時使用已儲存的完整路由。預設協助設定 Cloudflare Tunnel；使用者已有靜態站點及 HTTPS 路由時，保存現有 document root、公開網址和來源站網址，再沿用已運行的服務。此設定只需 `configure`。使用者要求在這台主機啟用時，預設以目前帳號安裝 Linux `systemctl --user` 或 macOS LaunchAgents，並固定使用 HTTP/2 連接 Cloudflare edge。缺少相容的 `cloudflared` 時，安裝器會在目前帳號的目錄下載並核對官方執行檔。Cloudflare 說明或使用者貼上的 `sudo cloudflared service install …` 範例不代表選擇系統服務。只有使用者在範例之外明確要求系統層級服務時，才採用該範圍。首次建立 Tunnel 時，請提供主機上私密的 Tunnel token 檔案路徑；已有設定時可沿用個人保存的 token。若實際 token 曾貼進聊天，先引導使用者輪替 token，再使用替換後的本機 token 檔案。操作步驟見 [個人網站設定](references/site-setup.md)。
3. 在有站點寫入權的主機執行。設定完成後，通常只需要 HTML 路徑和 slug。依使用者指示才使用 `--replace` 更新既有內容。

   ```text
   python "<skill-dir>/scripts/hosting.py" publish "<path>/index.html" --slug sample-report
   ```

4. 設定有來源站網址時，預設比對來源和公開網址的 HTTP 200 與 SHA-256。只在驗證通過後交付為已驗證的公開網址。若失敗，回報實際狀態與本機檔案，並檢查站點設定與快取。

使用、版本、更新或回饋見 [生命週期](references/lifecycle.md)。
