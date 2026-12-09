# 靜態網站設定

使用維護者控制的站點資料夾與公開 HTTPS 網址。產物固定寫入該資料夾下的 `public/<project>/<slug>/index.html`。可以把 `public/` 設成現有 HTTPS 靜態伺服器的文件根目錄，或啟動這個共用程式的 loopback 來源站。

```text
python "<skill-dir>/scripts/hosting.py" --root "<site-root>" serve --port 8000
```

使用來源站時，在既有反向代理或 Cloudflare Tunnel 設定將選定 hostname 指向來源站。把使用中的根 HTTPS 網址傳給 `--public-url`，來源站根網址傳給 `--origin-url`。Python 的來源站只監聽 loopback。使用反向代理逾期時，核對來源端和公開端的 SHA-256。Cloudflare Tunnel 的部署步驟依主機及帳號而異。[Cloudflare Tunnel 文件](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/)

站點目錄需要支援原子重新命名及硬連結，例如常見 Linux、APFS 和 NTFS 檔案系統。部署與站點認證保留在管理者設備。安裝 Skill 本身不會啟動伺服器或修改站點。已在發佈位置的相同報告可重新驗證。更新內容前先確認覆寫意圖。
