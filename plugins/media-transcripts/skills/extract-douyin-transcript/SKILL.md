---
name: extract-douyin-transcript
description: 取得抖音單支影片的字幕或逐字稿，適用於抖音網址、短連結及含連結的完整分享文案。
---

# 抖音字幕與逐字稿

將抖音網址或整段分享文案當成單一參數傳入，在工作資料夾保存輸出。

```text
python3 "<skill-dir>/scripts/douyin_capture.py" "<抖音連結或完整分享文案>" --out "./video"
```

- `status: transcript` 時讀取 `transcript` 及 `subtitle`。用 SRT 時間碼核對引文，並標明來源是抖音字幕（`douyin_caption`）或本機語音辨識（`audio_asr`）。分享文案及章節名稱可用來定位影片。
- 腳本先找影片字幕，缺字幕才下載含音軌的媒體並執行本機語音辨識。`audio_ready` 代表有媒體可繼續轉錄。若公開影片無法擷取，可用使用者提供的影片、音訊或字幕繼續。已取得的內容及取證限制要說清楚。
- 依使用者需求整理、解讀或製作報告。有公開發佈需求時才進入發佈流程。

首次設定、選項和錯誤排查見 [抖音擷取](references/douyin.md)。版本、更新或回饋見 [生命週期](references/lifecycle.md)。
