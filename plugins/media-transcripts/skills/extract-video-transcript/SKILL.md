---
name: extract-video-transcript
description: 讀取使用者貼上的 YouTube、抖音或 B 站網址及分享文案，取得逐字稿供解讀、摘要、查找引文或製作報告，也可轉錄本機影片或音訊。
compatibility: Python 3.10+. YouTube uses yt-dlp and a supported JavaScript runtime. Douyin uses a Chromium browser. Local transcription requirements depend on the source.
---

# 影片字幕與逐字稿

1. 使用者貼上 YouTube 或抖音影片連結時，先取得來源內容。兩種來源使用同一指令，可貼單一網址或保留完整分享文案。YouTube 使用 `yt-dlp[default]` 與支援的 Node 或 Deno。抖音使用同一 Plugin 的 `extract-douyin-transcript`，詳細設定見該 Skill。

   ```text
   python3 "<skill-dir>/scripts/fetch_video.py" "<影片網址或完整分享文案>" --out "./video"
   ```

   B 站網址、短鏈、BV 號及分享文案交給同一 Plugin 的 `extract-bilibili-transcript`。提供本機音訊或影片時直接走 [本機轉錄](references/transcription.md)。

2. 讀取 `status` 與 `source`，區分平台字幕、翻譯和語音辨識。字幕可用時先讀字幕，否則使用確認有音軌的媒體轉錄。`audio_ready` 或 `media_ready` 表示仍需完成轉錄。回報具體限制和可用素材。
3. 閱讀逐字稿，從原始字幕時間碼核對引文，再依需求摘要、解析或製作報告。只有使用者要求公開分享時才進入發佈流程。

使用方式、版本、更新或回饋見 [生命週期](references/lifecycle.md)。
