# Skill Lifecycle Marketplace

跨平台 Skills 與 Plugins 的安裝和維護來源。[English](README.en.md)

## 可用 Plugins

- **Media Transcripts**（`media-transcripts`）提供 `extract-youtube-transcript` 和 `extract-video-transcript`。
- **Visual Reports**（`visual-reports`）提供 `report-writing-policy`、`create-and-publish-report` 和 `publish-report`。
- **Marketplace Maintenance**（`marketplace-maintenance`）提供維護清單用的 `skill-manager`。

清單含版本、用途、來源、維護者、聯絡方式及授權狀態。[目前清單](docs/catalog.md)

## 安裝與使用

1. 取得整個 Marketplace 目錄。正式發布後，可用 GitHub 的 **Download ZIP** 或 Release 的來源程式碼 ZIP。公開檔下載可用瀏覽器，GitHub 帳號由所選宿主的政策決定。
2. 在 **Codex** 中開啟此專案。ChatGPT Desktop 的 Work／Codex 可重啟後在 Plugins Directory 選擇 `Skill Lifecycle Marketplace`，再安裝 Plugin。支援 Plugin CLI 的版本也可在 shell 加入 Marketplace 和安裝。
3. 在 **Claude Code** 可在 shell 執行下列命令，或在 session 以 `/plugin` 開目錄選擇。Marketplace 路徑是解壓後具有兩個 manifest 的根目錄。
4. 在新 session 問「用 skill-manager 審查這個 Skill 的版本、相依性和驗證步驟」。Codex 可用 `$skill-manager` 選取。Claude Code 可用 `/marketplace-maintenance:skill-manager` 或自然語言。

```text
codex plugin marketplace add /path/to/skill-marketplace
codex plugin list --marketplace skill-lifecycle-marketplace --available --json
codex plugin add marketplace-maintenance@skill-lifecycle-marketplace

claude plugin marketplace add /path/to/skill-marketplace
claude plugin install marketplace-maintenance@skill-lifecycle-marketplace
claude plugin list
```

在 Windows PowerShell，把路徑換成引號包住的實際資料夾。未來 GitHub 發布後，可用 Catalog 中的 `organization/repository` 取代本機路徑。ChatGPT 一般網頁版的 Plugin Directory、個人 Skills 上傳與 Workspace Marketplace 是不同功能。Plus 的本機 Codex 可用性依客戶端和帳號而異。Enterprise 管理員可在 GitHub 設定完成後匯入。平台步驟與限制見[安裝及更新指南](docs/install.md)與[相容性矩陣](docs/compatibility.md)。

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
