# yt-dlp 實務

在可管理的 Python 環境安裝或更新。YouTube 完整支援需要 EJS 和支援的 JavaScript runtime。Deno 通常會自動啟用，有 Node.js 22 以上時可用 `--js-runtimes node`。一行版可傳 `--js-runtimes node`。

```bash
python3 -m pip install -U 'yt-dlp[default]'
```

[yt-dlp 選項](https://github.com/yt-dlp/yt-dlp#usage-and-options) · [EJS 設定](https://github.com/yt-dlp/yt-dlp/wiki/EJS)

## 手動字幕與中繼資料

```bash
yt-dlp --no-playlist --skip-download --dump-json "<url>"
yt-dlp --no-playlist --list-subs "<url>"
yt-dlp --no-playlist --skip-download --write-subs --no-write-auto-subs \
  --sub-langs 'zh-Hant,zh-TW,zh,zh-Hans,zh-CN,en' --sub-format 'vtt/srt' \
  -o 'video/%(id)s.%(ext)s' "<url>"
python3 scripts/sub2txt.py "video/<id>.zh-TW.vtt" -o "video/<id>.txt"
```

將轉換命令換成實際產生的字幕檔名。人工字幕不可用時，改用 `--no-write-subs --write-auto-subs`。逗號清單會下載所有符合的軌道。用 `--sub-langs 'zh-Hant,en'` 產生兩語對照所需的獨立字幕檔。根據 `--list-subs` 的實際代碼調整。

## 音訊與本機 ASR

```bash
yt-dlp --no-playlist -f ba -o 'video/%(id)s.%(ext)s' "<url>"
yt-dlp --no-playlist -f ba -x --audio-format m4a -o 'video/%(id)s.%(ext)s' "<url>"
whisper "<audio-file>" --model small --task transcribe --output_format txt --output_dir ./video
```

第一行保留原始容器，第二行轉 M4A 時需要 ffmpeg。Whisper CLI 可在 Python 環境以 `python3 -m pip install -U openai-whisper` 安裝，另需 ffmpeg 和相應的模型權重。首次執行可能需要下載模型。

## 格式、章節、清單與直播

```bash
yt-dlp -F "<url>"
yt-dlp -f b -S 'res:720' "<url>"
yt-dlp --skip-download --print '%(chapters)j' "<url>"
yt-dlp --playlist-items 1-5 -o '%(playlist_index)s-%(id)s.%(ext)s' "<playlist>"
yt-dlp --live-from-start "<url>"
```

`-f b` 只選含視訊和音訊的單檔格式，`-S 'res:720'` 是排序偏好。高畫質獨立影音流通常需要 ffmpeg 合流。

## 失敗時

- `Requested format is not available`：用 `-F` 查可用格式，或試 `-f b`。
- `No supported JavaScript runtime`：檢查 EJS 與 Deno 或 Node。缺少 runtime 時可用格式和字幕可能受限。
- 字幕只有 `WEBVTT` 或轉換後無內容：換語言或改走音訊辨識。
- HTTP 429：停止密集重試，稍後再執行。批次可加 `--sleep-requests 1` 降低請求頻率。
- 登入或 bot 驗證：可在有權存取的本機工作階段使用 `--cookies-from-browser chrome` 或既有的 `--cookies cookies.txt`。一行版提供相同參數。Cookie 檔留在本機，避免列印或附上。
