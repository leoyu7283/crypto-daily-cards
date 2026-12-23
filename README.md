# 每日加密觀點牆

Leo Yu（創作者經濟 IMO / [@imo_weekly](https://www.threads.net/@imo_weekly)）的每日加密圖卡資產庫與公開觀點牆。

這個 repo 是**零建置靜態網站**：沒有 `package.json`、沒有打包步驟。把整個 repo 根目錄交給 Cloudflare Pages 即可上線。

## 資料夾結構

```text
.
├── index.html                 # 公開觀點牆（讀取 data/index.json）
├── data/
│   └── index.json             # 首頁清單，新到舊排序
├── scripts/
│   └── render_card.py         # 定案版 4:5（1080×1350）圖卡渲染器
├── archive/
│   └── YYYY/MM/YYYY-MM-DD-slug/
│       ├── card.png           # 當日 4:5 圖卡
│       ├── card.json          # 圖卡資料（含 slug、source_url）
│       └── posts.md           # 新聞來源 + Threads / X / Substack Notes 草稿
└── README.md
```

每一則日更都放在 `archive/YYYY/MM/YYYY-MM-DD-slug/`。`slug` 建議用日期加短英文主題，例如 `2026-12-23-bitmine-eth-5pct`。

## 如何新增一則日更

1. 用 `scripts/render_card.py` 產出當日 `card.png`（或直接放入已定稿的 PNG）。
2. 建立資料夾 `archive/YYYY/MM/YYYY-MM-DD-slug/`，放入：
   - `card.png`
   - `card.json`：沿用圖卡 JSON，刪掉本機 `out` 路徑，並補上 `slug` 與 `source_url`
   - `posts.md`：寫上新聞來源網址，以及 Threads、X、Substack Notes 三份定稿
3. 在 `data/index.json` **最前面**新增一筆（維持新到舊），欄位如下：

```json
{
  "date": "YYYY-MM-DD",
  "slug": "YYYY-MM-DD-slug",
  "tag": "標籤",
  "title": "標題",
  "subtitle": "副標",
  "card_png": "archive/YYYY/MM/YYYY-MM-DD-slug/card.png",
  "card_json": "archive/YYYY/MM/YYYY-MM-DD-slug/card.json",
  "posts_md": "archive/YYYY/MM/YYYY-MM-DD-slug/posts.md",
  "source_url": "https://...",
  "opinion": "Leo 觀點摘要",
  "posts": {
    "threads": "Threads 草稿全文",
    "x": "X 草稿全文",
    "substack": "Substack Notes 草稿全文"
  }
}
```

4. 本機預覽（請用 HTTP 伺服器，直接開 `file://` 會讀不到 JSON）：

```bash
python3 -m http.server 8080
```

然後打開 `http://127.0.0.1:8080/`。

5. commit 並 push。若已接上 Cloudflare Pages，正式站會自動更新。

觀點牆支援關鍵字搜尋、標籤篩選，以及詳情視窗裡的圖卡下載、原文連結、三平台草稿切換與一鍵複製。複製時會在空白行插入零寬空白（U+200B），避免貼到社群平台時空行被吃掉。

## 三步接到 Cloudflare Pages

1. 登入 [Cloudflare Dashboard](https://dash.cloudflare.com/)，進入 **Workers & Pages**，選 **Create** → **Pages** → **Connect to Git**，授權並選取 `leoyu7283/crypto-daily-cards`。
2. 設定建置：
   - Framework preset：`None`
   - Build command：**留空**
   - Build output directory：`/`
   - Root directory：`/`（repo 根目錄）
3. 按 **Save and Deploy**。完成後會得到 `https://<project>.pages.dev` 這類網址；之後每次 push 到正式分支都會自動重新部署。

這是把靜態網站直接託管在 Cloudflare Pages 上，訪客打開的就是觀點牆本身。若之後要換成自己的網域，再到該 Pages 專案的 **Custom domains** 綁定即可。

## 本機圖卡渲染

`scripts/render_card.py` 是定稿渲染器，預設字型與 Chrome 路徑仍指向原本的本機環境。公開網站本身不需要執行這支腳本；它只負責產出要放進 `archive/` 的 PNG。
