---
name: extract-video-transcript
description: 擷取抖音或 YouTube 單支影片字幕，或轉錄本機影片與音訊，用於整理重點、提取引文或取得逐字稿。只處理 YouTube 時可用較專門的 YouTube Skill。
compatibility: Python 3.10+ and yt-dlp for URL extraction. YouTube needs a supported JS runtime. Local ASR needs Whisper CLI, ffmpeg and model weights.
---

# 影片字幕與逐字稿

1. 在任務指定的工作資料夾保存原始字幕、音訊與轉錄。提供本機音訊或影片時直接走 [本機轉錄](references/transcription.md)。
2. URL 來源先取字幕和中繼資料。準備 `yt-dlp[default]`。YouTube 可使用受支援的 Node 或 Deno。下列為 Node 範例。

   ```text
   python "<skill-dir>/scripts/fetch_video.py" "<video-url>" --out "./video" --js-runtimes node
   ```

3. 讀取 `status` 與 `source`。缺字幕時保留確認有音軌的媒體供本機 ASR。依照來源區分手動字幕、自動字幕、自動翻譯及 ASR。轉錄未完成時回報已取得的資料和具體限制。
4. 逐段閱讀並用原始時間碼核對引文。範例要求為「把我提供的本機影片轉成逐字稿，列出可核對的關鍵時間點」。使用者提出獨立報告或外部分享時，先確認其交付與分享範圍。

使用方式、版本、更新或回饋見 [生命週期](references/lifecycle.md)。
