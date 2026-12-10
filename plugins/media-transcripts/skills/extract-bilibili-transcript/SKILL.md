---
name: extract-bilibili-transcript
description: 取得 Bilibili（B 站）影片的逐字稿，支援 BV 號、影片網址、b23.tv 短鏈、分享文案與多 P 影片的指定分段。
---

# B 站字幕與逐字稿

以安裝 `yt-dlp` 的 Python 執行。在工作目錄保存逐字稿及時間碼。

```text
python3 "<skill-dir>/scripts/fetch_bilibili.py" "<BV 號、B 站網址或分享文案>" --out "./video"
```

- 多 P 影片預設使用網址的 `p` 或第一 P。用 `--page N` 可指定分段。每個分段各自輸出 `<BV>-p<N>.txt` 和 `.srt`。
- `status: transcript` 時讀取 `transcript` 和 `subtitle`。標明人工字幕（`bilibili_subtitle`）、自動字幕（`bilibili_ai_subtitle`）或本機語音辨識（`audio_asr`）。彈幕無法用來核對口播。
- B 站可能要求登入才能取得字幕。需要登入時，可請使用者提供主機上僅含 B 站登入資訊的 Netscape cookie 檔案路徑，再傳入 `--cookies PATH`。登入資料留在本機，輸出及回覆只使用影片和字幕資料。
- 缺字幕時，使用有音軌的媒體和 Media Transcripts 內的本機 faster-whisper。模型與 Python 相依版本見 `extract-douyin-transcript` 的 `references/douyin.md`。可加 `--no-asr` 只保留媒體。`media_ready` 表示可供轉寫，尚無逐字稿。遇到區域或登入限制時，可用使用者有權提供的本機媒體或字幕。此流程支援一般影片，直播、互動影片及回放需另行處理。

使用、版本、更新或回饋見 [生命週期](references/lifecycle.md)。
