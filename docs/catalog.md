# Plugin 和 Skill 清單 / Plugin and skill catalog

**Skill Lifecycle Marketplace** (`skill-lifecycle-marketplace`)

**Repository** https://github.com/TQ-Optoelectronics/skills

**Maintainer** CW-B-W

**Email** cw.brad.wang@gmail.com

**License** Unlicensed / 未提供授權

## marketplace-maintenance · 0.1.0

Maintain a cross-platform skill marketplace, from inventory and feedback through validation and release.

- [`skill-manager`](../plugins/marketplace-maintenance/skills/skill-manager/SKILL.md) — Maintain this Marketplace's source repository. Use for skill inventory, adoption, authoring, packaging, feedback and patch triage, manifests, validation, versioning, releases, rollback, and deprecation.

## media-transcripts · 0.1.0

Retrieve video captions or prepare local speech-to-text for YouTube, Douyin and local media.

- [`extract-video-transcript`](../plugins/media-transcripts/skills/extract-video-transcript/SKILL.md) — 擷取抖音或 YouTube 單支影片字幕，或轉錄本機影片與音訊，用於整理重點、提取引文或取得逐字稿。只處理 YouTube 時可用較專門的 YouTube Skill。
- [`extract-youtube-transcript`](../plugins/media-transcripts/skills/extract-youtube-transcript/SKILL.md) — 用 yt-dlp 取得 YouTube 單支影片的字幕、逐字稿或中繼資料。依序嘗試人工字幕、自動字幕、翻譯字幕，缺字幕時保留音訊供本機語音辨識。

## visual-reports · 0.2.0

Create evidence-based Traditional Chinese HTML reports and publish approved reports to a configured static site.

- [`create-and-publish-report`](../plugins/visual-reports/skills/create-and-publish-report/SKILL.md) — 從 YouTube、抖音、文章、論文等來源取證，製作繁體中文單檔 HTML 圖解報告。使用者明確要求發佈時，交由 publish-report 在其設定的網站發佈並驗證。
- [`publish-report`](../plugins/visual-reports/skills/publish-report/SKILL.md) — 使用個人已設定的 HTTPS 網址發佈單檔 HTML 報告並核對 SHA-256。初次設定時，預設使用管理者提供的 Cloudflare Tunnel；也可沿用現有靜態網站。
- [`report-writing-policy`](../plugins/visual-reports/skills/report-writing-policy/SKILL.md) — 將已閱讀的影片逐字稿、文章或論文寫成繁體中文離線圖解 HTML 報告。讓讀者用最短時間掌握完整論證，再按需要深入摘要、技術機制、證據和取捨。
