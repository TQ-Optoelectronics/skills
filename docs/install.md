# 安裝與更新 / Installing and updating

On Mac, use **Plugins → Add → Add a marketplace** to register the GitHub source. For updates, use **Plugins → Settings → Marketplace → Upgrade**. The marketplace source and release branch are in the [Mac quick-start](../README.en.md#mac-quick-start-codex-desktop).

| 操作 | Codex CLI / Desktop | Claude Code | ChatGPT 管理的 Marketplace |
| --- | --- | --- | --- |
| 加入與查詢 | `codex plugin marketplace add PATH` 或發布後用 `ORG/REPO --ref BRANCH`。用 `codex plugin marketplace list` 和 `codex plugin list --marketplace MARKET --available --json`。Desktop 在 Plugins Directory 用 **Add → Add a marketplace** 填 GitHub 來源與分支。 | `claude plugin marketplace add PATH` 或 Git URL。用 `/plugin` 的 Discover 與 Marketplaces 頁籤。 | Admin console → Plugins → Add → Import marketplace。用 Repository URL、選填 ref 與子目錄（這個目錄在根層），授權 GitHub connector。 |
| 安裝與啟用 | 支援的 CLI 用 `codex plugin add PLUGIN@MARKET`，Desktop 從 Plugins Directory 安裝。確認 `enabled`，受信任專案可個別設置 variant 的 `[plugins."PLUGIN@MARKET"]`。 | `claude plugin install PLUGIN@MARKET`，必要時用 `claude plugin enable PLUGIN@MARKET`。確認 user、project、local scope。 | 管理員指定 Available、workspace install 或 Disable。成員從目錄安裝或啟用可用項目，必要時自行授權所需服務。 |
| 查版本 | `codex plugin list --json` 及安裝包內的 `references/lifecycle.json`。 | `claude plugin list` 及包內 metadata。 | 請 Agent 讀包內 lifecycle metadata。用 Catalog、GitHub Releases 或管理員匯入結果核對。 |
| 更新 catalog | Git 來源可在 **Plugins → Settings → Marketplace** 點 **Upgrade**，或用 `codex plugin marketplace upgrade MARKET`。 | `claude plugin marketplace update MARKET`。 | 管理員等待每日同步或選 **Sync now**，查看結果。Refresh plugin list 重新整理畫面。 |
| 更新已安裝包 | 在實測的 Desktop 後端，**Upgrade** 刷新 GitHub 目錄並更新較舊的已安裝包。開新對話，核對包內 metadata。CLI 可用 `codex plugin add PLUGIN@MARKET` 重新安裝。 | `claude plugin update PLUGIN@MARKET`。可從 Marketplace 的 UI 用 Update marketplace 更新適用的已安裝包。第三方來源的 auto-update 預設關閉，可在 UI 啟用。 | 管理員檢查 import/sync 結果、版本及政策。成員開新 session 查版本。既有 session 的即時替換需由實際 Workspace 驗證。 |
| 新增 Skill 或 Plugin | 既有包新增 Skill 須載入新版。新 Plugin 出現在清單後依政策安裝。新 session 驗證。 | 同樣先更新包。新 Plugin 在 Discover 手動安裝。可用 `/reload-plugins` 或重開。 | 同步可新增 Plugin，起始政策通常 Available。管理員可另調整預設安裝政策。 |
| 移除 | Desktop 點 Uninstall 或 `codex plugin remove PLUGIN@MARKET`。可另移除已加入的 Marketplace。 | `claude plugin uninstall PLUGIN@MARKET`。另有 `claude plugin marketplace remove MARKET`。 | Installed 設定移除或停用。管理員管理 workspace 可用性。 |
| 回退 | 在獨立資料夾解壓舊 tag 或取可信舊 checkout。停用或移除較新版，避免同名 marketplace 選錯，再安裝舊版並核對。Git 來源可在加入時指定 `--ref TAG`。 | 用舊 tag checkout 的本機目錄加 Marketplace。先移除同名來源的安裝，再指向舊 checkpoint。版本化快取切換後重新載入。 | 管理員評估匯入時固定 tag/commit，或使用新的修復版。現有 tenant 原地切換如何影響使用者需要驗證。 |

For a fully offline install, use the extracted local directory and a compatible CLI or desktop host. Standalone: extract the individual Skill ZIP, keep the folder name and resources. Codex can use the documented project or user `.agents/skills` directory. Claude Code uses project or user `.claude/skills`. On eligible ChatGPT surfaces, use **Plugins → Skills → Add → Upload from your computer** and review the import. Only use standalone upload for Skills whose tools and execution environment the host supports. Refresh a standalone install by backing up the current folder and replacing it with the reviewed package scope, then reload the session.

If a command differs on the installed build, inspect local `--help`. The installed version and the source revision can differ. Check both before reporting an update. [Compatibility and primary sources](compatibility.md)
