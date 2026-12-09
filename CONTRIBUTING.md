# Contributing / 參與改善

## 意見與草稿

請提供 Skill、Plugin 及版本、平台及安裝範圍，以及問題、實際結果、期望行為及重現步驟。功能建議可說明目前做法與想解決的問題。先移除憑證、客戶內容、裝置路徑、個資與無關對話。

- **Email** 使用 Catalog 內的維護者地址。可附變更摘要、原始版本、測試結果、diff、patch 或修改後檔案。地址待補時可先保留草稿。
- **GitHub Issues** 公開後先搜尋類似問題，再選正確的範本。漏洞走 [Security](SECURITY.md) 所列的私人管道。
- **GitHub PR** 可 fork、從正式分支建立短期分支、commit、push 到自己的 fork 再開 PR。對原倉庫的寫入權限由 GitHub 管理。

## 修改 Skill 或 Plugin

1. Identify the published source path and version in the installed lifecycle JSON. Create a separate working copy based on that revision and compare it with the current stable source.
2. Edit the canonical skill and related resources. Use the official creator when available, the [manifest conventions](docs/architecture.md), and the smallest relevant test fixture.
3. Run `python tools/marketplace.py generate`, `python tools/marketplace.py check`, then `python -m unittest discover -s tests -v`. Identify which platforms actually ran.
4. Report the behavior change, test results, base version, compatibility impact and any required migrations. A patch against a trusted checkout can be generated with `git diff --binary HEAD -- plugins/path`. Use `git add -N -- path` for newly added files in that patch. Recipients review the patch and run `git apply --check` before applying.
5. Share through Email or a PR. Confirm destination and attachments before sending or posting. Clearly identify AI-assisted changes and verify the content and dependencies yourself.

Submit material you own or have permission to redistribute. Record upstream licenses and attribution obligations. A maintainer must clear contributions under the current repository licensing decision and review test results before publishing. Use the [release workflow](docs/release.md) for role and branch details.
