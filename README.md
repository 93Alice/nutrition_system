# 台灣食品營養分析系統 🥗

> **展示專案** — 整合 FastAPI 後端、React 前端、模組化 NRF 評分引擎與 Gemini AI 助手的食品營養查詢平台

## 線上展示

> ⚠️ Demo 需本機啟動，請參考下方快速啟動說明。

🔗 **[點此體驗 Demo](https://sleeps-yearly-commercial-profiles.trycloudflare.com)**

> 若頁面載入較慢，請稍候

## 畫面截圖

### 首頁

![首頁搜尋區塊](frontend/src/assets/screenshots/01-home.jpg)

### 食品分析結果

![食品分析結果](frontend/src/assets/screenshots/02-result.jpg)

### 評分分析

![評分分析條形圖](frontend/src/assets/screenshots/03-waterfall.jpg)

### 營養概覽 視覺化

![營養概覽](frontend/src/assets/screenshots/04-nutrilens.jpg)

### Top N 排行榜

![排行榜](frontend/src/assets/screenshots/05-ranking.jpg)

### AI 營養助手

![AI 助手](frontend/src/assets/screenshots/06-assistant.jpg)

## 專案簡介

本系統以台灣衛生福利部食品藥物管理署（FDA）公開的食品成分資料庫為基礎，實作食品營養分析平台。資料更新日期為 **2026/4/30**。

系統包含三大核心功能：

- **單一食品深度分析** — 輸入名稱或 FDA 編號，系統幫你算出這個食品的綜合評分（0–100 分），並用圖表說明哪些營養素是亮點、哪些要注意
- **Top N 動態排行榜** — 可以依不同目標（高蛋白、低鈉、低熱量…）篩選出前 N 名食品，也可以只看特定類別
- **AI 營養助手** — 串接 Gemini 2.5 Flash，說出健康目標（例如「健身增肌吃什麼？」），
  AI 會從資料庫中篩選出符合的選項，並給出個人化的飲食建議。

---

## 功能展示

### 食品查詢

輸入食品名稱（如「雞胸肉」）或 FDA 整合編號（如 f0_30），系統回傳：

- 營養評分（0–100 分，A/B/C/D 等級） — 算出這個食品整體對健康的貢獻有多高
- 標籤 — 例如「NOVA 1（未加工）」代表食品加工程度低；「高升糖」提醒血糖管理族群注意份量；「蛋白質品質高」表示這個食品的蛋白質人體吸收效率好
- 健康警示 — 如反式脂肪超標、鈉含量極高、屬於高度加工食品等，系統會主動提醒
- 評分分析 — 用水平條形圖顯示每個營養素對最終分數的加分或扣分，讓使用者清楚知道「為什麼這個分數」
- 營養概覽 — 以圓環圖呈現這份食品能補充多少今天的蛋白質需求、消耗多少鈉的每日上限，並以三色燈號標示是否達標或需要注意

### Top N 食品排行榜

依指標排行前 N 名，支援：

- **11 種排行指標**：營養評分、高蛋白、高纖、高鈣、高鐵、高鉀、高維生素C、高維生素D、低糖、低鈉、低熱量
- **食品類別篩選**：只看「豆魚蛋肉」的高蛋白排行，或只看「蔬菜類」的低熱量排行
- **5 種族群方案**：一般成人、健身增肌、孕婦、糖尿病、慢性腎臟病
- **排行審計透明度**：排行榜會顯示「共從多少筆食品中篩選、排除了哪些資料及原因」，讓使用者信任結果

### AI 營養助手

對話式問答，例如：

- 我想減脂，推薦飽足感高且熱量低的食物
- 健身增肌需要吃什麼？
- 運動後補充蛋白質的最佳食物？
- 孕期需要注意哪些營養素？

AI 助手使用 Gemini 2.5 Flash 進行意圖解析與自然語言回覆生成。

---

## 快速啟動

### 一鍵啟動（Windows，含公開網址）

專案提供 `start_dev.bat` 腳本，可以一次啟動所有服務並透過 Cloudflare Tunnel 產生公開網址。

**前置需求：**

- 已安裝 Python 虛擬環境（`.venv`）並完成 `pip install -r requirements.txt`
- 已安裝 Node.js 並在 `frontend/` 執行過 `npm install`
- 已安裝 [cloudflared](https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/)

**執行方式：**

```bash
start_dev.bat
```

腳本會依序：

1. 啟動 FastAPI 後端（`localhost:8000`）
2. 建立後端 Cloudflare Tunnel，產生公開後端網址
3. 提示你貼上後端網址，自動寫入 `frontend/.env`
4. 啟動 React 前端（`localhost:5173`）
5. 建立前端 Cloudflare Tunnel，產生可分享的公開前端網址

---

### 使用 Makefile（Windows 環境）

專案提供 `Makefile` 作為統一的啟動入口，底層呼叫對應的腳本或指令。

**前置需求**（與手動啟動相同）：已安裝 Python 虛擬環境、Node.js 套件，以及 [cloudflared](https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/)。

| 指令             | 說明                                                |
| ---------------- | --------------------------------------------------- |
| `make`           | 顯示可用指令說明                                    |
| `make dev`       | 本地開發模式，檢查 `.env` 後分別開啟前後端視窗      |
| `make start_dev` | 執行 `start_dev.bat`，含 Cloudflare Tunnel 公開網址 |

> **注意**：`make dev` 執行前會自動檢查 `frontend/.env` 中的 `VITE_API_BASE` 是否包含 `localhost`，若設定為遠端網址會被攔截並提示修改。

```bash
# 顯示說明
make

# 本地開發（分開啟動前後端視窗）
make dev

# 含公開網址（透過 Cloudflare Tunnel）
make start_dev
```

---

### 手動啟動

#### 公開網址（Cloudflare Tunnel）

需要開啟四個終端機，依序執行：

**終端機 1 — 啟動後端**

```bash
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

**終端機 2 — 建立後端公開網址**

```bash
cloudflared tunnel --url http://localhost:8000
```

複製終端機中出現的 `https://your-random-words.trycloudflare.com` 網址。

**設定前端環境變數**

將網址填入 `frontend/.env`：
VITE_API_BASE=https://your-random-words.trycloudflare.com

**終端機 3 — 啟動前端**

```bash
cd frontend
npm run dev
```

**終端機 4 — 建立前端公開網址**

```bash
cloudflared tunnel --url http://localhost:5173
```

複製終端機中出現的網址，即可分享給他人使用。

---

#### 本地開發（localhost）

**後端**

```bash
# 1. 安裝套件
pip install -r requirements.txt
playwright install chromium

# 2. 環境設定
copy .env
# 填入 DATABASE_URL 與 GEMINI_API_KEY

# 3. 初始化資料庫並匯入 FDA 資料
python -m scripts.ingest_data

# 4. 啟動 API 伺服器
uvicorn app.main:app --reload --port 8000
```

服務啟動後可至 `http://127.0.0.1:8000/docs` 查看 Swagger 互動文件。

**前端**

```bash
# 1. 安裝套件
npm install

# 2. 環境設定
# 填入 VITE_API_BASE

# 3. 啟動開發伺服器
npm run dev
# → http://localhost:5173
```

---

## 資料來源

食品成分資料來源：[台灣衛生福利部食品藥物管理署](https://consumer.fda.gov.tw/Food/tfnd.aspx?nodeID=178)，更新日期 2026/4/30。
