# Plugin 和 Skill 清單 / Plugin and skill catalog

**Skill Lifecycle Marketplace** (`skill-lifecycle-marketplace`)

**Repository** https://github.com/TQ-Optoelectronics/skills

**Maintainer** CW-B-W

**Email** cw.brad.wang@gmail.com

**License** Unlicensed / 未提供授權

## marketplace-maintenance · 0.1.0

Maintain a cross-platform skill marketplace, from inventory and feedback through validation and release.

- [`skill-manager`](../plugins/marketplace-maintenance/skills/skill-manager/SKILL.md) — Maintain this Marketplace's source repository. Use for skill inventory, adoption, authoring, packaging, feedback and patch triage, manifests, validation, versioning, releases, rollback, and deprecation.

## media-transcripts · 0.3.0

Retrieve video captions or prepare local speech-to-text for YouTube, Douyin, Bilibili and local media.

- [`extract-bilibili-transcript`](../plugins/media-transcripts/skills/extract-bilibili-transcript/SKILL.md) — 取得 Bilibili（B 站）影片的逐字稿，支援 BV 號、影片網址、b23.tv 短鏈、分享文案與多 P 影片的指定分段。
- [`extract-douyin-transcript`](../plugins/media-transcripts/skills/extract-douyin-transcript/SKILL.md) — 取得抖音單支影片的字幕或逐字稿，適用於抖音網址、短連結及含連結的完整分享文案。
- [`extract-video-transcript`](../plugins/media-transcripts/skills/extract-video-transcript/SKILL.md) — 讀取使用者貼上的 YouTube、抖音或 B 站網址及分享文案，取得逐字稿供解讀、摘要、查找引文或製作報告，也可轉錄本機影片或音訊。
- [`extract-youtube-transcript`](../plugins/media-transcripts/skills/extract-youtube-transcript/SKILL.md) — 用 yt-dlp 取得 YouTube 單支影片的字幕、逐字稿或中繼資料。依序嘗試人工字幕、自動字幕、翻譯字幕，缺字幕時保留音訊供本機語音辨識。

## visual-reports · 0.2.3

Create evidence-based Traditional Chinese HTML reports and publish approved reports to a configured static site.

- [`create-and-publish-report`](../plugins/visual-reports/skills/create-and-publish-report/SKILL.md) — 從 YouTube、抖音、B 站、文章、論文等來源取證，製作繁體中文單檔 HTML 圖解報告。使用者明確要求發佈時，交由 publish-report 在其設定的網站發佈並驗證。
- [`publish-report`](../plugins/visual-reports/skills/publish-report/SKILL.md) — 使用個人已設定的 HTTPS 網址發佈單檔 HTML 報告並核對 SHA-256。初次設定時，預設使用管理者提供的 Cloudflare Tunnel；也可沿用現有靜態網站。
- [`report-writing-policy`](../plugins/visual-reports/skills/report-writing-policy/SKILL.md) — 將已閱讀的影片逐字稿、文章或論文寫成繁體中文離線圖解 HTML 報告。讓讀者用最短時間掌握完整論證，再按需要深入摘要、技術機制、證據和取捨。
