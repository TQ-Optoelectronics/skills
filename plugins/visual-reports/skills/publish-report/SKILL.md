---
name: publish-report
description: 使用個人已設定的 HTTPS 網址發佈單檔 HTML 報告並核對 SHA-256。初次設定時，預設使用管理者提供的 Cloudflare Tunnel；也可沿用現有靜態網站。
compatibility: Python 3.10+ and a writable site root. Cloudflare setup uses cloudflared 2025.4.0+ with a Linux systemd user manager or a macOS login session. Other hosts can use an existing static site.
---

# 發佈與分享 HTML 報告

1. 使用者明確要求公開或取得可分享網址時，確認 HTML、目的地、slug 與覆寫意圖。字幕、媒體、草稿和私密附件留在網站目錄之外。保存的網址可重用，每次仍依當次指定的分享範圍執行。
2. 優先重用個人設定。缺少設定時，只詢問缺少的站點資料夾、公開 HTTPS 根網址與預設 project。用 `configure` 儲存設定。預設協助設定 Cloudflare Tunnel；使用者已有靜態站點時，沿用其站點。安裝背景服務前，確認使用者要在這台主機啟用，並請其提供存在主機上的 Tunnel token 檔案路徑。操作步驟見 [個人網站設定](references/site-setup.md)。
3. 在有站點寫入權的主機執行。設定完成後，通常只需要 HTML 路徑和 slug。依使用者指示才使用 `--replace` 更新既有內容。

   ```text
   python "<skill-dir>/scripts/hosting.py" publish "<path>/index.html" --slug sample-report
   ```

4. 設定有來源站網址時，預設比對來源和公開網址的 HTTP 200 與 SHA-256。只在驗證通過後交付為已驗證的公開網址。若失敗，回報實際狀態與本機檔案，並檢查站點設定與快取。

使用、版本、更新或回饋見 [生命週期](references/lifecycle.md)。
