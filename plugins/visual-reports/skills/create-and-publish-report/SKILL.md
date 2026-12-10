---
name: create-and-publish-report
description: 從 YouTube、抖音、B 站、文章、論文等來源取證，製作繁體中文單檔 HTML 圖解報告。使用者明確要求發佈時，交由 publish-report 在其設定的網站發佈並驗證。
compatibility: Requires access to the supplied sources, a local writable folder and a browser for render checks. Remote posting requires an authorized publishing destination.
---

# 來源整理與發佈

1. 依交付物決定流程。使用者提供來源並要求報告時，完成取證與 HTML 報告，再交付本機檔案。單純詢問、整理重點或快速理解時，可在對話回答。報告預設重建主要論點、因果、關鍵例子與限制，依讀者背景調整深度。
2. 先讀原始內容。YouTube、抖音及本機影片都用 Media Transcripts Plugin 的 `extract-video-transcript`。B 站使用同一 Plugin 的 `extract-bilibili-transcript`。各來源均可貼網址或完整分享文案。可沿用使用者提供的字幕或轉錄，依逐字稿及時間碼取證。文章用原始全文，論文用原始 PDF 或全文。取得原文受限時，標明可讀範圍。保留 URL、時間碼、頁碼或段落供核對。
3. 依同一 Plugin 內的 `report-writing-policy` 製作繁體中文、手機優先的離線單檔 HTML。先定主軸和速讀摘要，檢查正文是否涵蓋完整論證，用圖解呈現機制、比較與取捨。標清證據與不確定性，在瀏覽器檢查版面。
4. 以使用者指定的工作目錄保存素材、草稿與成品。新報告選用 ASCII slug。更新使用者已指定的報告時沿用 slug。使用者明確要求發佈、分享或取得公開連結時，依同一 Plugin 內的 `publish-report` 核對檔案、站點、公開範圍與覆寫意圖。得到授權後執行發佈，交付本機檔案與已驗證的網址。
5. 使用者要求調整格式時先修正本篇。可重用的格式偏好經使用者同意後再更新個人範本。

離線範例要求「請把這篇論文做成繁體中文單檔 HTML 圖解報告」。公開範例要求「請將我確認的這份 HTML 發佈到我設定的報告網站，並驗證公開網址」。

使用、版本、更新或回饋見 [生命週期](references/lifecycle.md)。
