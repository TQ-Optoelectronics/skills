# 抖音擷取

- 需要 Chrome、Edge、Brave 或 Chromium。找不到瀏覽器時，用 `--browser PATH` 指定執行檔。擷取只使用暫存瀏覽器設定檔，讀取公開網頁收到的影片資料。頁面在無頭瀏覽器載入失敗時可用 `--headed` 檢查。若影片需要登入或在此網路無法播放，請使用有權使用的本機媒體或字幕。
- 沒有可用字幕時，在執行此腳本的 Python 環境安裝 `python3 -m pip install "faster-whisper==1.2.1" "av<19"`。此版本的 faster-whisper 需要 PyAV 19 以前的音訊解碼介面。首次轉寫需要下載模型權重。預設 CPU、int8、`small` 模型。可用 `--language zh` 指定中文，或用 `--asr-model` 指定模型大小或本機模型目錄。媒體在本機轉寫。
- `ffmpeg` 或 `imageio-ffmpeg` 可將含聲 MP4 抽成 M4A。缺少工具或抽取失敗時，會保留原 MP4 供轉錄。語音辨識在獨立程序內執行，失敗時檢查輸出的 `asr` 說明再利用已下載的媒體。
- `--info-only` 只查中繼資料。`--media none` 只取字幕。`--asr off` 仍可取得字幕或保留媒體，略過語音辨識。

- Linux 預設以 Chromium 沙箱啟動。六秒探測若確認是 namespace、zygote 或沙箱初始化失敗，腳本會記錄診斷，用新的暫存設定檔停用沙箱重啟一次。普通逾時與 macOS、Windows 維持平台預設。已確認是可信的隔離 Linux 容器時，可用 `--no-sandbox` 略過探測。
