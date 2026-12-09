# Yeega Studio Agent

Yeega Studio 作品集網站的作品查詢 Agent。訪客用一句話描述需求，Agent 透過語意搜尋（RAG）從網站作品與 GitHub README 中找出相關內容，回答並附上作品連結。

> ✅ 已上線：[yeegastudio.com/agent/](https://yeegastudio.com/agent/)

---

## 功能

- 依分類介紹作品，並引導訪客依序看：AI 應用 → API 串接 → Web App → RPA 自動化
- 用自然語言描述需求，例如「每週手工整理 Excel 報表很花時間」，推薦相關作品並附連結
- 回答作品細節，例如「Highlight Hunter 用什麼技術」，內容來自該作品的 GitHub README
- 沒有相關作品時直接說明沒有找到，不推薦不相關的作品
- 需求太模糊時，先問一個釐清問題；跟作品無關的問題會說明只能回答作品相關內容
- 只根據搜尋到的資料回答；作品連結由程式附上，不讓模型自己寫網址

## 架構

```mermaid
flowchart LR
    subgraph 匯入["匯入（資料更新時執行）"]
        A[網站作品卡片] --> C[整理與清理]
        B[GitHub README<br/>GitHub API] --> C
        C --> D[切片<br/>依 ## 標題] --> E[Embedding] --> F[(index.json)]
    end
    subgraph 查詢["查詢（每次提問）"]
        Q[訪客問題<br/>Turnstile 真人驗證] --> W[Cloudflare Worker<br/>api.yeegastudio.com<br/>加上暗號 header]
        W --> API[FastAPI on Cloud Run<br/>/api/ask]
        API --> L[LLM Agent]
        L -- 描述需求／問細節 --> S[search_projects<br/>語意搜尋＋門檻]
        L -- 問某類有哪些作品 --> G[list_projects<br/>依分類列出]
        F --> S
        S --> L
        G --> L
        L --> R[回答＋程式附上的作品連結]
    end
```

## 開發中學到的事

每一項都是評估、測試或部署前查官方文件時發現的問題，記錄「發現 → 原因 → 做法」。

| 發現 | 原因 | 做法 |
|---|---|---|
| 模型推薦作品時，把網址寫壞（`youtu.be/5的`），還編出不存在的網址 | 讓 LLM 轉述網址並不可靠 | 回答中的網址一律移除，連結由程式依工具結果附上 |
| 模型沒搜尋就直接回答，內容是自己編的 | system 規則裡舉的例子讓模型以為自己已經知道答案 | 模型沒呼叫工具時，由程式用訪客原句代為搜尋，再讓模型根據結果回答 |
| 短關鍵字搜尋分數不準：「寄信通知」0.38，但完整句子 0.55；「區塊鏈」反而有 0.48 | 模型會把問題縮成關鍵字，小型 embedding 模型對短文字的判斷不穩 | 要求用訪客完整句子搜尋，並用 11 題校準及格線（相關 0.49～0.76、不相關 0.37～0.43 → 取 0.45） |
| 問作品細節時，該作品的 README 段落被濾掉 | 卡片是摘要，分數總是最高，用「片段跟第 1 名的差距」過濾會壓掉同作品的細節段落 | 改成先挑「作品」（最高分接近第 1 名的作品），再回傳這些作品的所有過線段落 |
| 加入本專案自己的 README 後，3 題評估失敗 | README 裡的範例問題提到其他作品，搜尋時混進結果 | 本專案只用作品卡片，不匯入自己的 README |
| 訪客描述需求，模型卻呼叫「依分類列出」工具 | 小模型在兩個工具間選錯 | 工具說明寫明使用時機；附上的連結只保留回答中真的有提到的作品 |
| 換成 OpenAI embedding 後，原本的及格線 0.45 會擋掉相關作品（TripTab 只有 0.45） | 不同 embedding 模型的分數分布不同：OpenAI 相關 0.45～0.67、不相關 0.21～0.27，本機模型相關 0.49～0.76、不相關 0.37～0.42 | 門檻依模型各自校準（OpenAI：及格線 0.40、作品差距 0.07）；搜尋資料也依模型分檔，向量不混用 |
| 想讓 Cloudflare 轉送到 Cloud Run 時加上暗號 header，但 DNS 直接指向 run.app 行不通 | Cloud Run 依主機名稱分辨服務；Cloudflare 免費方案不能改寫轉送的主機名稱（官方文件：企業版才有） | 改用 Cloudflare Worker 接 `api.yeegastudio.com`，由 Worker 呼叫 run.app 並加上暗號；Cloud Run 沒有暗號一律回 403 |
| Turnstile 真人驗證的 token 只能驗證一次、5 分鐘內有效，聊天會連續送很多則訊息 | 官方規定 token 單次使用，重複使用會回 `timeout-or-duplicate` | 每則訊息用一個新 token：用完就 reset，在背景為下一題重新驗證；本機用官方測試金鑰連問兩題確認可行（後來改成通行證，見下面「每題都要勾選」那列） |
| 上線後第一次提問畫面顯示 43.7 秒，但 Cloud Run 記錄這個請求只花 8.9 秒 | 原本按下送出才開始真人驗證，計時也從按下送出開始，驗證時間被算進回答時間 | 改成進頁面先蓋遮罩、完成驗證才能提問，送出時直接用準備好的 token → 正式網址實測 5.6 秒 |
| 每題都要一個新 token，被 Cloudflare 判定可疑的訪客（VPN、隱私設定嚴格的瀏覽器等）會變成每問一題就要勾選一次 | token 單次使用，加上「每題都驗證」的設計 | 第一次通過驗證後，後端發「通行證」（HMAC 簽章、綁訪客 IP、不用存狀態），之後帶通行證即可；每次回答換新，閒置 3 分鐘才重新驗證。本機測試：竄改、換 IP、過期都會被擋，第二題起不用再驗證 |

**其他設計**

- **Tool Executor＋Pydantic**：工具參數先用 Pydantic 驗證（分類用 `Literal` 限定四種），再依名稱對應函式執行；工具說明書的 JSON Schema 也由同一個 Pydantic model 產生
- **引導順序由程式決定**：每次回答後，頁面依「AI 應用 → API 串接 → Web App → RPA 自動化」建議下一個還沒看過的分類，不交給模型決定，確保每次一致

## 評估

`eval/cases.json` 共 17 題，涵蓋分類列出、有符合、作品細節、沒有符合、需求模糊、無關問題。自動檢查附上的作品是否正確（必須出現／可以出現／不可出現）、回答是否提到關鍵內容、回答裡有沒有網址。

| 階段 | 題數 | 通過率 | 說明 |
|---|---|---|---|
| 單一搜尋工具 | 10 | 8/10 → 10/10 | 修正短關鍵字與沒搜尋就回答兩個問題後，連續 2 次 10/10 |
| 加入分類工具與新作品 | 16 | 13/16 → 15/16 → 16/16 | 排除本專案 README 汙染、修正工具選擇 → 15/16；剩下 1 題是題庫漏列合理作品（天氣報表也會處理 Excel），修正題庫後 16/16（1 次） |
| 加入 n8n 週報自動化 | 17 | 17/17 | 新增「n8n 用哪個 AI 模型」細節題；n8n 也會寄信，「自動寄信」題改成可以出現 n8n（OpenAI，1 次） |

前兩個階段為本機模型 `qwen3:4b-instruct`＋`qwen3-embedding:0.6b`（Ollama）的結果。

**本機 vs 雲端**（同一份 16 題、同一套程式，只切換 `.env` 的供應商設定）

| 供應商 | LLM | Embedding | 通過率 | 平均每題 |
|---|---|---|---|---|
| 本機 Ollama | `qwen3:4b-instruct` | `qwen3-embedding:0.6b` | 16/16 | 約 8.8 秒 |
| OpenAI | `gpt-6-luna`（Responses API，reasoning effort low） | `text-embedding-3-small` | 16/16 | 約 2.6 秒 |

各跑 1 次；本機在 MacBook（Apple 晶片）上執行。
加入 n8n 後（17 題）：OpenAI 17/17，每題約 2.1～4.8 秒；本機模型尚未重跑。雲端版每題的實際成本待加入用量記錄後計算。

## 技術與進度

✅ 完成　🔄 進行中　⏳ 規劃中

**核心（P0）**

| 技術 | 用在哪裡 | 進度 |
|---|---|---|
| Python | Agent 主流程、匯入、搜尋、API | 🔄 |
| LLM API | 本機 Ollama 與 OpenAI Responses API，用 `.env` 切換 | ✅ |
| Tool Calling | 模型在 `search_projects`（語意搜尋）與 `list_projects`（依分類列出）之間自己選擇，結果交回後再回答 | ✅ |
| Prompt／Context Design | 只根據搜尋結果回答、沒有符合、需求模糊、無關問題的規則 | 🔄 |
| JSON Schema／Pydantic | 工具參數驗證、API 輸入輸出格式 | ✅ |
| Tool Executor | 依工具名稱對應「參數格式＋執行函式」 | ✅ |
| Agent Loop | 多輪工具呼叫，最多 4 輪 | ✅ |
| State Management | 單次提問的對話、工具紀錄、來源作品 | 🔄 |
| Error Handling | 工具不存在、參數錯誤、模型連不上、逾時、超過最大輪數 | 🔄 |
| FastAPI | `POST /api/ask`、`GET /api/health` | ✅ |

**正式作品（P1）**

| 技術 | 用在哪裡 | 進度 |
|---|---|---|
| Embedding／RAG | 卡片＋README 切片、向量化，依模型分檔存（本機 Ollama／OpenAI） | ✅ |
| Vector Search | 餘弦相似度＋及格線＋作品相對門檻（自行實作） | ✅ |
| Agent Evaluation | 17 題自動評估（附上的作品、回答關鍵內容、不可出現網址） | 🔄 |
| Logging | 每次請求記錄耗時、工具、來源作品 | 🔄 |
| Security／Guardrails | 輸入長度、每 IP 每分鐘次數、每日總量、CORS 白名單、Turnstile 真人驗證（伺服器端 Siteverify）＋通行證（閒置 3 分鐘才重新驗證）、只接受 Worker 轉送（暗號 header，直連 Cloud Run 一律 403） | 🔄 |
| Git／Deployment | 後端部署於 Google Cloud Run（金鑰放 Secret Manager），經 Cloudflare Worker（`api.yeegastudio.com`）轉送；網站在 Cloudflare Pages | ✅ |
| SQLite | 儲存向量與請求紀錄 | ⏳ |
| Pytest | 測試工具、搜尋與 API | ⏳ |
| MCP | 把工具包成 MCP Server | ⏳ |
| Docker | `Dockerfile` 打包 API 部署到 Cloud Run（只放執行需要的程式與資料，聊天頁不打包） | 🔄 |
| 多家模型串接與比較 | `model.py` 可切換供應商；已完成本機 Ollama 與 OpenAI 的比較（正確率、速度），成本記錄與其他供應商待加入 | 🔄 |

## 下一步：多家模型串接練習

目前已比較本機 Ollama 與 OpenAI（見「評估」）。接下來把更多 LLM 供應商接進來，用同一套方法比較：

- **串接**：`model.py` 加入其他供應商（例如 Claude），各家工具呼叫與對話格式的差異都在 `model.py` 裡轉換，Agent 流程（`agent.py`、`tools.py`）不改；用 `.env` 的 `LLM_PROVIDER` 切換
- **比較方式**：同一份 17 題評估題庫，記錄每家的通過率、每題平均秒數、每題成本（依 API 回傳的 token 用量計算）
- **公平比較**：embedding 固定用同一個模型、同一份搜尋資料，只換 LLM，避免搜尋結果不同影響結果
- **產出**：結果整理成比較表放在這份 README，並記下各家串接時遇到的差異

## 專案結構

```
yeega-studio-agent/
├── app/               Agent 本體
│   ├── main.py          FastAPI：/api/ask、暗號檢查、Turnstile 驗證、使用次數限制、CORS
│   ├── agent.py         Agent Loop 與 system 規則
│   ├── tools.py         兩個工具的說明書、Pydantic 參數驗證、Tool Executor
│   └── model.py         呼叫 LLM：本機 Ollama／OpenAI Responses API，依供應商管理對話格式
├── rag/               匯入與搜尋
│   ├── ingest.py        抓 README、清理、切片、向量化 → data/index-<模型>.json
│   ├── search.py        語意搜尋與分數門檻
│   └── embedding.py     文字轉向量、相似度
├── data/
│   └── projects.py      網站作品資料
├── eval/              評估題庫與執行腳本
├── web/               聊天頁（本機測試用；正式頁面在 yeegastudio.com/agent/）
├── worker/            Cloudflare Worker：api.yeegastudio.com → Cloud Run，加上暗號 header
├── Dockerfile         Cloud Run 映像檔
├── .gcloudignore      部署時排除的檔案
└── requirements.txt
```

## 本機執行

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env              # 填入 OPENAI_API_KEY；.env 不會上傳
```

供應商用 `.env` 切換：`LLM_PROVIDER`、`EMBED_PROVIDER` 填 `openai` 或 `ollama`。
用本機模型時需要 [Ollama](https://ollama.com)，並先下載模型：

```
ollama pull qwen3:4b-instruct
ollama pull qwen3-embedding:0.6b
```

在專案最外層執行：

```
python -m rag.ingest              # 建立搜尋資料 data/index-<embedding 模型>.json
python -m eval.run_eval           # 執行評估
python -m fastapi dev app/main.py # 啟動 API 與聊天頁 → http://127.0.0.1:8000
```

## 資料來源

只使用公開資料：[yeegastudio.com](https://yeegastudio.com) 的作品頁，以及作品的公開 GitHub repo README。
