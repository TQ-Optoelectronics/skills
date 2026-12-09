# Skill Lifecycle Marketplace

跨平台 Skills 與 Plugins 的安裝和維護來源。[English](README.en.md)

## Mac Codex 圖形介面快速開始

1. 在 Mac 下載 [Marketplace ZIP](https://github.com/TQ-Optoelectronics/skills/archive/refs/heads/master.zip)，在 Finder 雙擊解壓縮。
2. 在 ChatGPT 桌面 App 切換到 **Codex**。在側邊欄 **Projects** 旁按 **+**，選 **Local → Next**。在 **Source folders** 加入解壓後含有 `README.md`、`marketplace.json` 和 `plugins` 的資料夾，再按 **Create project**。
3. 按 **⌘Q** 結束 App，再重新開啟。回到剛加入的本機專案，在側邊欄開啟 **Plugins**。於市集選單選 **Skill Lifecycle Marketplace**，分別在 **media-transcripts** 和 **visual-reports** 按 **Install**，即可取得五個 Skills。
4. 在該專案開新對話。輸入 `$extract-youtube-transcript` 並選取 Skill，再貼上 YouTube 網址。撰寫圖解報告時可選 `$report-writing-policy`。

市集若未顯示，請確認選取的是解壓後的專案根資料夾，並重新啟動 App。[Codex 桌面市集官方說明](https://developers.openai.com/plugins/build/plugins#build-your-own-curated-plugin-list)

## 可用 Plugins

- **Media Transcripts**（`media-transcripts`）提供 `extract-youtube-transcript` 和 `extract-video-transcript`。
- **Visual Reports**（`visual-reports`）提供 `report-writing-policy`、`create-and-publish-report` 和 `publish-report`。
- **Marketplace Maintenance**（`marketplace-maintenance`）提供維護清單用的 `skill-manager`。

清單含版本、用途、來源、維護者、聯絡方式及授權狀態。[目前清單](docs/catalog.md)

## 其他平台

Codex CLI、Claude Code 及 Enterprise Workspace 的步驟見[安裝及更新指南](docs/install.md)與[相容性矩陣](docs/compatibility.md)。

## 查版本、更新、回退

問 Agent「我安裝的是哪一版」「有正式新版嗎」「先更新 Marketplace，再更新我已安裝的 Plugins」或「回到上一個穩定版」。安裝包的 `references/lifecycle.json` 提供 Plugin 版本。GitHub 正式發布後，可按 Release tag 查已發布版本。重新整理清單、更新已安裝包、安裝新 Plugin、啟用及重載 session 各有獨立操作。回退以可信 Release checkout 或 ZIP 為來源，安裝前確認目標版本與範圍。[操作方式](docs/install.md)

## 回饋與貢獻

可請 Agent 草擬 Email 或整理 patch。聯絡方式見 Catalog 和安裝包。具 GitHub 帳號者可自願使用 Issue 或 PR。寄送、公開投稿和附件上傳前，先確認內容與目的地。[貢獻方式](CONTRIBUTING.md) · [私人漏洞通報](SECURITY.md) · [授權狀態](LICENSE-PENDING.md)

## 維護者

用 Python 3.10+ 和 Git。建立虛擬環境後執行。

```text
python -m pip install -r requirements.txt
python tools/marketplace.py generate
python tools/marketplace.py check
python -m unittest discover -s tests -v
python tools/marketplace.py package
```

[驗證](docs/verification.md) · [架構](docs/architecture.md) · [發布流程](docs/release.md) · [版本記錄](CHANGELOG.md)
