# HTML 報告格式規範（house style）

目標：**手機上 8–12 分鐘讀完、可以離線開、不需要任何說明就懂。**

## 1. 檔案規則

| 項目       | 要求                                                                        |
| -------- | ------------------------------------------------------------------------- |
| 形態       | 單一 `.html`，CSS/JS 全內嵌；圖片若要放，base64 或同資料夾（總量 < 8 MB）                       |
| 外部資源     | **零**。不連 Google Fonts、不連 CDN、不放 iframe                                    |
| 檔名       | ASCII，`index.html`                                                        |
| 語系       | `<html lang="zh-Hant" data-theme="light">`                                |
| viewport | `<meta name="viewport" content="width=device-width, initial-scale=1">` 必備 |
| 主題       | 淺色預設；`data-theme` 切換深色，選擇存 `localStorage`                                 |
| 內容寬      | `--maxw: 1040px`                                                          |

## 2. 設計 token

```css
--bg --bg2 --surface --surface2       /* 底色 / 卡片底 */
--line --line2                        /* 分隔線（淡 / 強） */
--ink --ink2 --ink3                   /* 主文字 / 次文字 / 註解 */
--accent     /* 主色：青（結論、強調、圖說編號） */
--accent2    /* 副色：琥珀（警示、對照、光） */
--accent3    /* 第三色：靛（中介層、引用） */
--danger     /* 錯誤 / 裂 / 浪費 */
--fig-base --fig-line --fig-dim       /* SVG 專用：底、線、暗字 */
--chip --glow                          /* 極淡底色 */
```

深淺色只換這組變數，**不要在元件裡寫死色碼**。

## 3. 版面骨架

```html
<header class="hero">
  <div class="topbar">  .brand + button.toggle#tg </div>
  <div class="kicker">  來源 · 集數       </div>
  <h1> 主標 <span class="thin">副標</span> </h1>
  <div class="hero-meta"> 講者 · 身分 · 日期 · 長度→圖數 </div>
  <p class="lede"> 一句話結論（<em>標關鍵詞</em>） </p>
  <p class="lede-sub"> 一張圖一句話，約 N 分鐘 </p>
  <div class="hero-viz"> 三個圖示（可省） </div>
  <nav class="toc"> 錨點膠囊 </nav>
</header>

<section id="s1">
  <div class="sec-head">
    <div class="sec-num">01</div>
    <div><h2>結論式標題</h2><p class="sec-sub">補充一句</p></div>
  </div>
  <figure class="fig rv"> 圖 </figure>
  <p class="cap"> 一句話 </p>
</section>
...
<div class="disc"> 免責 </div>
<footer> 收尾 + 圖數/時間 </footer>
```

`<h2>` 寫**結論**（「瓶頸的三次搬家」），不要寫「第一章 產業概況」。

## 4. 元件

| class                          | 用途                   | 什麼時候用           |
| ------------------------------ | -------------------- | --------------- |
| `.lede` / `.lede-sub`          | 全篇一句話結論              | 每份一份            |
| `.hero-viz` > `.hv`            | 三個圖示 + 標籤 + 一句       | 概念有「階段」或「三要素」時  |
| `nav.toc`                      | 章節膠囊（3–8 個）          | 超過 2 個章節        |
| `figure.fig`                   | 一張圖                  | 一個論點一個          |
| `.fig-cap` .n                  | 圖說：編號 + **結論**       | 一定              |
| `.fig-scroll`                  | 寬圖的手機橫向容器            | SVG 寬 > 700     |
| `.cap`                         | 圖下的一句補充（左側青線）        | 建議都寫，但只寫一句      |
| `.kv`                          | 2–4 個關鍵數字            | 代替「數據段落」        |
| `.cards.g2/.g3` > `.card`      | 卡片，`.k` 小標 `.big` 大字 | 3 個並列論點         |
| `.rows` > `.row` > `.ic`+`.tx` | 圖示列（數字圈 + 粗體 + 說明）   | 代替條列清單          |
| `.cal`                         | 重點框                  | 一個轉折或一句引用的補充    |
| `.cal.q` + `.src`              | 引言框                  | 講者原話（保留限定條件）    |
| `.gl` > `dt`+`dd`              | 名詞速查（自動多欄）           | 有 8 個以上專有名詞     |
| `.disc`                        | 免責                   | 引用他人 / 提到公司或投資  |
| `.ovf-hint`                    | 「可左右滑動」提示            | **JS 自動加**，不要手寫 |

## 5. 五種現成圖型（都用 CSS/HTML，不用畫 SVG）

```html

<div class="flow3">
  <div class="fnode on"><span class="tag">2010s</span><h4>標題</h4><p>一句</p></div>
  <div class="arw">→</div> ...
</div>


<div class="vs">
  <div class="panel"><div class="h"><b>方案 A</b><span class="tag">標籤</span></div><p>一句</p></div>
  <div class="panel"> ... </div>
</div>


<div class="stack">
  <div class="layer"><div class="lb">TOP</div>
    <div class="segs"><div class="seg hi">A</div><div class="seg w">B</div></div>
  </div>
</div>


<div class="ladder">
  <div class="rung"><div class="nm">名稱</div><div class="bar"><i style="width:60%"></i></div><div class="d">標註</div></div>
</div>


<div class="tl"><div class="tl-node"><span class="yr">2025</span><b>2nm</b><i>說明</i></div> ... </div>
<div class="chain"><div class="lnk"><div class="dot"></div><span class="lb">環節</span>
  <div class="co"><i>公司</i><i>公司</i></div></div> ... </div>
```

這五種在手機上都會自動改成單欄（垂直），不需要另外寫 media query。

## 6. SVG 規則（最容易出錯的地方）

### 上色只能用 class

```html

<rect fill="var(--accent)"/>


<rect class="f-acc"/>
```

| 填充                                                                                                     | 描邊                                                                                     | 漸層停點                 | 文字                                               |
| ------------------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------- | -------------------- | ------------------------------------------------ |
| `.f-acc` `.f-acc2` `.f-acc3` `.f-danger` `.f-ink` `.f-ink2` `.f-dim` `.f-base` `.f-surface` `.f-white` | `.st-acc` `.st-acc2` `.st-acc3` `.st-line` `.st-div` `.st-div2` `.st-ink` `.st-danger` | `.sc-acc` `.sc-acc2` | `.s-t`（粗）`.s-t2`（次）`.s-t3`（mono 註解）`.s-num`（大數字） |

### 三個必踩的坑

1. **沒設 `fill="none"` 的圓形會變實心黑**。要「只描邊」就寫 `class="st-acc" fill="none"`。
2. **`<pattern>` 裡的元素也要用 class**，否則點陣圖會變整塊黑。
3. **`fill="none"` 要保留成屬性**（它不是變數，不要被改掉）。

### 尺寸

- `viewBox` 寬建議 720–880，高 200–360
- 文字最小 10.5（在 880 寬的 viewBox 裡），否則手機縮放後看不見
- 包在 `.fig-scroll` 裡（CSS 已設 `min-width:600px`）
- 每個 `<svg>` 加 `role="img"` + `aria-label="一句話描述"`

## 7. 手機規則

- 斷點：`640`（hero/toc）、`760`（流程/鏈）、`700`（卡片）、`600`（padding）
- 390px 寬是**第一驗收尺寸**，桌機是最後才看
- 表格 ≥ 3 欄就不要用 `<table>`，改卡片或 `.rows`
- 長英文字串（型號、公司名）加 `overflow-wrap:anywhere` 免得撐破

## 8. 內容寫作

每個有機制或比較的章節採用**先圖後文**。結論式標題後放主圖及短圖說，接著最多一小段可見補充。較長證據和解讀用預設收合的 `<details>`，以明確的 `<summary>` 標示內容。必要限定條件及來源保留在預設畫面。正文的圖文比例以 **7:3** 為排版方向，優先檢查手機，再檢查桌面。

圖解的交付門檻是至少 **70% 的核心命題**可透過圖、圖例和短圖說獨立理解。以不同命題的通過數除以核心命題總數。主結論依賴的關係每一項都須有圖，純文字卡片、裝飾圖及無比較基準的單一數字不計入。

| 規則  | 具體                                 |
| --- | ---------------------------------- |
| 圖內字數 | **每張圖 ≤ 160 字**（含圖內標籤）。超標就多畫一張或刪字  |
| 段落  | 不用 `<p>` 寫正文。要說明就放 `.cap` 或 `.cal` |
| 條列  | 不用 `<ul>`。改 `.rows` 或 `.kv`        |
| 圖說  | 寫結論，不寫圖名。「距離決定你能不能繼續用銅」＞「距離示意圖」    |
| 術語  | 第一次出現要在 `.gl` 有一條，或就地用括號解釋         |
| 引用  | 原話照抄，加 `— 誰說的`；限定條件（「不代表投資建議」）不能刪  |
| 不確定 | 標「口述、未確認」，不要寫得像官方數據                |

## 9. 交付前檢查清單

用 Chromium 或其他實際瀏覽器開啟本機 `index.html`，分別以 390px 和 1280px 檢查頁面。切換一次深色模式，確認頁內錨點和水平捲動。

- [ ] 逐一開啟頁內錨點，確認目標存在且沒有引用外部渲染資源
- [ ] 390px 截圖：顏色有出來、沒有孤字換行、沒有水平溢出
- [ ] 1280px 截圖：版面沒有被拉得太空
- [ ] 每個 `<figure>` 都有 `fig-cap`，且寫的是結論
- [ ] 390px 和 1280px 均完成遮文驗收。只看圖、圖例與短圖說，逐項記錄命題、對應圖、能讀出的關係及結果
- [ ] 至少 70% 的核心命題通過，且主結論依賴的關係全部能從圖讀出。修正後重驗
- [ ] 所有外部名詞都在 `.gl` 或就地解釋過
- [ ] 免責區塊在（有引用他人 / 提到公司）
- [ ] 檔名 ASCII、檔案 < 8 MB、沒有任何外部渲染依賴（允許可點擊的來源連結）
- [ ] 深色模式切一次，圖沒有變成看不清
