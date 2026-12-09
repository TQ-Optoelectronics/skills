---
name: publish-report
description: 將使用者明確指定的單檔 HTML 報告發佈到其設定的靜態網站。使用時確認檔案與目的地，核對公開網址與 SHA-256，支援更新既有報告。
compatibility: Python 3.10+, a user-controlled writable site root, a configured HTTPS endpoint, and network access for verification. The built-in origin server binds to loopback.
---

# 發佈與分享 HTML 報告

1. 使用者明確要求發佈或提供公開連結時，確認要分享的 HTML、目的地、project、slug 與是否覆寫。保留字幕、媒體、草稿和私密附件在網站目錄之外。若使用者說要私人分享，依其指定範圍處理。
2. 使用維護者提供的站點資料夾與公開 HTTPS 根網址。需要建立來源站時見 [靜態網站設定](references/site-setup.md)。Python 寫入 `<site-root>/public/<project>/<slug>/index.html`。更新已存在且內容不同的報告需要使用者授權的 `--replace`。
3. 在有寫入權與站點設定的主機執行範例。將示例網域、路徑、port、project 和 slug 換成使用者提供的值。

   ```text
   python "<skill-dir>/scripts/hosting.py" --root "<site-root>" publish "<path>/index.html" --project research --slug sample-report --public-url https://reports.example.org --origin-url http://127.0.0.1:8000 --verify
   ```

4. 核對公開 HTTPS 和來源站的 HTTP 200 及 SHA-256。若驗證失敗，告知實際狀態與命令回報的本機路徑。再次驗證前確認目前站點路由、快取及檔案內容。驗證通過後才把網址當作已公開交付。

使用、版本、更新或回饋見 [生命週期](references/lifecycle.md)。
