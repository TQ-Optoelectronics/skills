---
name: extract-youtube-transcript
description: 用 yt-dlp 取得 YouTube 單支影片的字幕、逐字稿或中繼資料。依序嘗試人工字幕、自動字幕、翻譯字幕，缺字幕時保留音訊供本機語音辨識。
compatibility: Python 3.10+, yt-dlp, a supported JavaScript runtime for YouTube. Local ASR additionally needs Whisper CLI, ffmpeg and model weights.
---

# YouTube 逐字稿

1. 選用使用者指定的工作資料夾並解析本 Skill 的腳本路徑。範例要求為「請下載這支影片的繁體中文字幕，缺字幕時提供可辨識的音訊」。
2. 使用 Python 虛擬環境安裝 `yt-dlp[default]`。使用受支援的 Node 或 Deno，版本詳見 [yt-dlp 實務](references/yt-dlp.md)。

   ```text
   python "<skill-dir>/scripts/fetch_youtube.py" "<youtube-url>" --out "./video" --js-runtimes node
   ```

3. 核對 stdout 的 `status`、`source`、`language` 與產物路徑。`--langs` 控制語言優先度。時間碼以原字幕為準。`translated_caption` 要標記來源為自動翻譯。
4. 音訊 fallback 提供 `--asr-language` 和 `--asr-model`。若只有 `audio_ready`，交付音訊並說明本機轉錄限制。外部轉錄服務需另取得使用者上傳授權。Cookie 僅使用者明確指定才讀用，檔案保留在本機。
5. 回答或交付逐字稿時提供來源、字幕類型與語言。用原始時間軸核對專有名詞、數字與引文。

使用方式、版本、更新或回饋見 [生命週期](references/lifecycle.md)。
