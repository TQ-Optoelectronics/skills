# Skill 生命週期 / Skill lifecycle

同一資料夾的 `lifecycle.json` 是這份安裝包的身分資料。它提供 Skill、Plugin、安裝包版本、來源路徑、Repository、正式分支、維護者、Email 與授權。`license_policy: unlicensed` 表示該版本公開時未附授權條款。其他 `null` 欄位表示尚未設定。宿主顯示 `local` 或快取路徑時，仍以這份資料中的 `plugin_version` 判斷包內版本。正常執行 Skill 時可略過本頁。

The adjacent `lifecycle.json` identifies this installed artifact. The `license_policy` value `unlicensed` records publication without a license grant. Other null fields indicate pending information. Read these files on request for support, versioning, updating, rollback, feedback, or contribution.

## 安裝、使用、更新與回退 / Install, use, update and roll back

1. 確認使用者的宿主、帳號與安裝範圍。以宿主列出 Marketplace 和已安裝 Plugin，開啟同一個 Skill 的 `SKILL.md` 查用途與範例。Cli 工具如不可用，依宿主介面提供等效操作。
2. 使用者要求查最新版時，讀 `releases_url` 的正式 Release 及其對應 tag，再讀同路徑的 `lifecycle.json` 比較 Plugin 版本。只有正式 Release 或受維護者指定的穩定分支可作為發布依據。本機模式只比較可信候選版，並表明資料來源。
3. 先更新 catalog，再核對 installed package 狀態。Codex CLI 視版本提供 `codex plugin marketplace upgrade MARKET` 和 `codex plugin add PLUGIN@MARKET`，以本機 `--help` 確認。Claude Code 使用 `claude plugin marketplace update MARKET`，再執行 `claude plugin update PLUGIN@MARKET`。ChatGPT Desktop 用 Plugins Directory。GitHub 匯入的 ChatGPT Marketplace 由管理員使用 **Sync now**。Workspace 安裝政策與成員啟用狀態需單獨核對。
4. 新 Plugin 先出現在 catalog。使用者仍須依宿主和政策安裝或啟用。既有 Plugin 增加 Skill 時，須取得新版 package。比對已安裝的 `lifecycle.json` 並開新 session。Claude Code 可用 `/reload-plugins`。
5. 要移除時使用宿主的 Uninstall 或 `codex plugin remove PLUGIN@MARKET`、`claude plugin uninstall PLUGIN@MARKET`。若只想停用，先用宿主的 Disable。
6. 要回退時先確認舊的可信 Release tag 與所需 Plugin 版本，保留使用者客製檔，使用舊版來源的獨立 checkout 或 ZIP。避免同時啟用相同名稱的兩個版本。安裝後核對版本。管理員可評估固定 GitHub 匯入 revision，依 workspace 實際支援操作。

When asked for a version, inspect local package metadata first. Use native controls for catalog refresh, package update, enablement and reload. Treat a new catalog entry as a separate install. When pinning a rollback, use an identified trusted release and verify the loaded version in a fresh session.

## 回饋 / Feedback

先記錄 Skill、Plugin、版本、使用平台與版本、安裝範圍、重現、預期與實際行為、改善建議及相關變更。讓使用者確認內容，刪除客戶、個人與內部識別資訊、憑證、完整對話與無關檔案。漏洞用已確認的私人聯絡管道。

- Email 適用所有使用者。從 `maintainer.email` 取得收件人，主旨可用 `[Plugin / Skill / Version] 簡短摘要`。交付收件人、主旨、正文與建議附件。若地址為 `null`，保留草稿並標示收件人待補。
- GitHub 適用自願使用帳號的使用者。搜尋 `issues_url` 的既有 Issues，再準備草稿。確認後才寄送 Email、建立或更新 Issue，或附加檔案。工具不足時交付可直接貼上的文字。

Draft in the user's language. Include environment, reproducible input, expected and observed behavior, and an optional sanitized attachment. Send or post only after explicit confirmation of the destination and contents.

## 貢獻與本機客製 / Contribute and customize

1. 以 `source_path` 取得對應 Release 的原始檔，對照最新版並保留原始 baseline。離線可用使用者提供的可信來源。
2. 在獨立副本更新必要的檔案，執行來源 Repository 的驗證。保留版本、變更原因、相容性與測試紀錄。
3. 無 GitHub 帳號者可用 Git 的 `git diff --no-index -- old-file new-file` 產生對照，或提供修改後的檔案。若對方需要可直接套用的 Git patch，從相符的來源 snapshot 在獨立 Git 工作樹修改，再用 `git diff --binary HEAD -- path/to/skill`。新增檔先 `git add -N -- new-file`，再產生 patch。
4. GitHub 貢獻者可以從來源 fork 建分支，附上相同資訊，經確認後才 push 到 fork 並開 PR。收件維護者審查、決定版本及發布。

Use a source working copy for a customization or contribution. Keep changes identifiable as local or proposed, with the base version and test results. Confirm before any external submission.
