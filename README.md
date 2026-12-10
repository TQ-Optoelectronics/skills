# Skill Lifecycle Marketplace

跨平台 Skills 與 Plugins 的安裝和維護來源。[English](README.en.md)

## Mac Codex 圖形介面快速開始

1. 在 **Codex Desktop** 側邊欄開啟 **Plugins**，選 **Plugins** 分頁。
2. 點 **Add → Add a marketplace**，填入以下欄位。
   - **Source** `https://github.com/TQ-Optoelectronics/skills.git`
   - **Git ref** `master`
   - **Sparse paths** 留空。
3. 點 **Add marketplace**。在 **Skill Lifecycle Marketplace** 市集中分別點 **media-transcripts** 和 **visual-reports** 的 **Install**。
4. 開啟新的 Codex 對話，貼上 YouTube、抖音或 B 站連結（可貼整段分享文案），請 Codex 讀取逐字稿與整理重點。也可選取 `$extract-video-transcript`。撰寫圖解報告時可選 `$report-writing-policy`。

### 從 GitHub 更新

開啟 **Plugins → Settings → Marketplace**，點 **Skill Lifecycle Marketplace** 旁的 **Upgrade**。Codex 會從 `master` 取得最新清單，並在有更高版本時更新已安裝的 Plugin。開新對話即可使用更新後的 Skills。若清單出現你想使用的新 Plugin，請從市集安裝。

## 可用 Plugins

- **Media Transcripts**（`media-transcripts`）提供共用入口 `extract-video-transcript`，以及專用的 `extract-youtube-transcript`、`extract-douyin-transcript` 和 `extract-bilibili-transcript`。
- **Visual Reports**（`visual-reports`）提供 `report-writing-policy`、`create-and-publish-report` 和 `publish-report`。
- **Marketplace Maintenance**（`marketplace-maintenance`）提供維護清單用的 `skill-manager`。

清單含版本、用途、來源、維護者、聯絡方式及授權狀態。[目前清單](docs/catalog.md)

## 其他平台

Codex CLI、Claude Code 及 Enterprise Workspace 的步驟見[安裝及更新指南](docs/install.md)與[相容性矩陣](docs/compatibility.md)。

## 查版本、更新、回退

問 Agent「我安裝的是哪一版」「有正式新版嗎」「先更新 Marketplace，再更新我已安裝的 Plugins」或「回到上一個穩定版」。安裝包的 `references/lifecycle.json` 提供 Plugin 版本。GitHub 正式發布後，可按 Release tag 查已發布版本。重新整理清單、更新已安裝包、安裝新 Plugin、啟用及重載 session 各有獨立操作。回退前確認可信發布標籤、目標版本與範圍。[操作方式](docs/install.md)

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
