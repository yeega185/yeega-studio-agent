# Yeega Studio Agent

Yeega Studio 作品集網站的作品查詢 Agent。訪客用一句話描述需求，Agent 透過語意搜尋（RAG）從網站作品與 GitHub README 中找出相關內容，回答並附上作品連結。

> 🚧 開發中：目前在本機開發，第一版上線後會更新這份文件。

---

## 預計功能

- 用自然語言描述需求，例如「每週手工整理 Excel 報表很花時間」，推薦相關作品並附連結
- 回答作品細節，例如「Highlight Hunter 用什麼技術」，內容來自該作品的 GitHub README
- 沒有相關作品時直接說明沒有找到，不推薦不相關的作品
- 需求太模糊時，先問一個釐清問題
- 只根據搜尋到的資料回答，資料裡沒有的細節不自行補充

## 架構

```mermaid
flowchart LR
    subgraph 匯入["匯入（資料更新時執行）"]
        A[網站作品卡片] --> C[整理與清理]
        B[GitHub README<br/>GitHub API] --> C
        C --> D[切片<br/>依 ## 標題] --> E[Embedding] --> F[(向量資料)]
    end
    subgraph 查詢["查詢（每次提問）"]
        Q[訪客問題] --> L[LLM Agent]
        L -- 呼叫 search_projects --> S[語意搜尋<br/>餘弦相似度]
        F --> S
        S -- 相關作品與段落 --> L
        L --> R[回答＋作品連結]
    end
```

- **匯入**：把網站作品與 README 整理成文字、切成段落、轉成向量後存起來。只在資料更新時執行
- **查詢**：LLM 透過 Tool Calling 呼叫搜尋工具，程式算出最相關的作品與段落後交回 LLM，LLM 只根據這些資料回答

## 技術與進度

✅ 完成　🔄 進行中　⏳ 規劃中

**核心（P0）**

| 技術 | 用在哪裡 | 進度 |
|---|---|---|
| Python | Agent 主流程與所有工具 | 🔄 |
| LLM API | 本機 Ollama（`qwen3:4b-instruct`）已串接；雲端 LLM 待接 | 🔄 |
| Tool Calling | 已驗證「模型要求查詢 → 程式執行 → 結果交回 → 模型回答」；搜尋工具開發中 | 🔄 |
| Prompt／Context Design | 角色、只根據資料回答、沒有符合、需求模糊時的規則 | 🔄 |
| JSON Schema／Pydantic | 工具參數已用 JSON Schema 描述；Pydantic 驗證待做 | 🔄 |
| Agent Loop | 單輪查詢已跑通；多輪迴圈與最大步數待做 | 🔄 |
| Tool Executor | 依工具名稱對應函式執行 | ⏳ |
| State Management | 管理單次提問的對話與工具結果 | ⏳ |
| Error Handling | 查無資料、模型逾時、超過最大步數 | ⏳ |
| FastAPI | `POST /api/ask` 給網站呼叫 | ⏳ |

**正式作品（P1）**

| 技術 | 用在哪裡 | 進度 |
|---|---|---|
| Embedding／RAG | 本機 `qwen3-embedding:0.6b`；文字轉向量、README 抓取與切片已完成 | 🔄 |
| Vector Search | 餘弦相似度（自行實作） | 🔄 |
| Git／Deployment | 版本控制已使用 Git；後端預計部署於 Google Cloud Run，網站在 Cloudflare Pages | 🔄 |
| SQLite | 儲存向量與請求紀錄 | ⏳ |
| Agent Evaluation | 題庫自動檢查選到的作品與回答是否正確 | ⏳ |
| Pytest | 測試工具、搜尋與 API | ⏳ |
| Logging | 記錄每次請求、工具呼叫與耗時 | ⏳ |
| Security／Guardrails | API Key 管理、輸入長度與使用次數限制 | ⏳ |
| MCP | 把工具包成 MCP Server | ⏳ |
| Docker | 打包部署 | ⏳ |

## 開發階段

1. **本機驗證**：本機模型、工具呼叫、embedding 語意搜尋 🔄
2. **第一版上線**：RAG 搜尋（作品卡片＋README）、雲端 LLM、FastAPI、部署 ⏳
3. **補齊核心**：多工具、Agent Loop、狀態管理、Pydantic、錯誤處理 ⏳
4. **正式作品**：SQLite、評估題庫、測試、Logging、安全、MCP、Docker ⏳

## 專案結構

```
yeega-studio-agent/
├── app/               Agent 本體
│   ├── agent.py         主流程（重寫中）
│   ├── model.py         呼叫 LLM（目前為本機 Ollama）
│   └── tools.py         提供給 LLM 的工具與工具說明
├── rag/               匯入與搜尋
│   ├── ingest.py        用 GitHub API 抓 README、清理、依標題切片
│   └── embedding.py     文字轉向量、相似度計算
├── data/              資料
│   └── projects.py      網站作品資料（名稱、類別、狀態、說明、標籤、連結）
└── docs/              文件
```

## 本機執行

需要 Python 3 與 [Ollama](https://ollama.com)，並先下載模型：

```
ollama pull qwen3:4b-instruct
ollama pull qwen3-embedding:0.6b
python3 -m pip install requests
```

在專案最外層執行（`-m` 讓 Python 從專案最外層找各資料夾的程式）：

```
python3 -m rag.ingest       # 抓 README 並切片
python3 -m rag.embedding    # 測試語意相似度
```

## 資料來源

只使用公開資料：[yeegastudio.com](https://yeegastudio.com) 的作品頁，以及作品的公開 GitHub repo README。
