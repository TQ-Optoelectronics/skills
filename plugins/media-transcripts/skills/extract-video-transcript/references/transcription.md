# 字幕與音訊

- YouTube 用 `--langs` 調整字幕語言。若選到 YouTube 翻譯字幕，在報告標明。時間軸直接查下載的 VTT，不用從純文字推算時間。
- 抖音支援 `douyin.com/video/<id>` 和解析到影片頁的 `v.douyin.com` 短連結。yt-dlp 的抖音擷取器可能無法讀到 `aweme_detail`。用有權存取該影片的瀏覽器工作階段，必要時傳入 `--cookies-from-browser`。無法取得影片時，用使用者提供的本機音訊或影片。頁面文案只能當中繼資料。
- 有 Whisper CLI 與 ffmpeg 時腳本會跑本機 ASR。需要指定中文時可加 `--asr-language zh`。已取得本機影片也可以直接執行 `whisper input.mp4 --model small --task transcribe --output_format txt --output_dir "<work-folder>"`。
- 若結果為 `audio_ready`，使用環境已有且允許處理的語音辨識工具繼續。先檢查混合流確實包含音軌。第三方服務只在獲得上傳授權時使用。轉錄未完成時，回報目前可取得的素材及具體問題。
