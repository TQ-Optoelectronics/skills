# 字幕與音訊

- YouTube 用 `--langs` 調整字幕語言。若選到 YouTube 翻譯字幕，在報告標明。時間軸直接查下載的 VTT，不用從純文字推算時間。
- 抖音預設使用同一 Plugin 的 `extract-douyin-transcript`，支援短連結、影片頁及分享文案。需要瀏覽器或轉寫設定時，讀取該 Skill 的 `references/douyin.md`。頁面文案只能當中繼資料。
- 有 Whisper CLI 與 ffmpeg 時YouTube 擷取器會跑本機 ASR。需要指定中文時可加 `--asr-language zh`。已取得本機影片也可以直接執行 `whisper input.mp4 --model small --task transcribe --output_format txt --output_dir "<work-folder>"`。
- 若結果為 `audio_ready`，使用環境已有且允許處理的語音辨識工具繼續。先檢查混合流確實包含音軌。第三方服務只在獲得上傳授權時使用。轉錄未完成時，回報目前可取得的素材及具體問題。
