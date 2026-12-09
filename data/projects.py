"""作品資料。group 決定作品分類與 Agent 引導訪客的順序（GROUPS 由上到下）。"""

GROUPS = ["AI 應用", "API 串接", "Web App", "RPA 自動化"]

PROJECTS = [
    # ---------- AI 應用 ----------
    {
        'id': 'yeega-studio-agent',
        'keywords': ['Yeega Studio Agent', '這個 Agent', 'AI 助理'],  # 回答裡出現這些字，才附上這個作品的連結
        'group': 'AI 應用',
        'name': 'Yeega Studio Agent（本頁的 AI 助理）',
        'category': 'AI Agent · RAG',
        'status': 'Building',
        'description': '作品集網站的 AI 助理，也就是現在回答你的這個 Agent。用 embedding 語意搜尋網站作品與 GitHub README（RAG），LLM 透過 Tool Calling 自己選擇要搜尋或依分類列出作品，並用評估題庫量測回答正確率。',
        'tags': ['Python', 'FastAPI', 'RAG', 'Embedding', 'Tool Calling', 'Pydantic', 'Ollama'],
        'links': [
            {'label': 'GitHub', 'url': 'https://github.com/yeega185/yeega-studio-agent'},
        ],
    },
    {
        'id': 'highlight-hunter',
        'keywords': ['Highlight Hunter'],  # 回答裡出現這些字，才附上這個作品的連結
        'group': 'AI 應用',
        'name': 'Highlight Hunter',
        'category': 'Multimodal AI · Video',
        'status': 'Exploring',
        'description': 'FPS 遊戲（Apex Legends）精華剪輯工具。用 Whisper 在本機辨識語音（例如「破甲」「倒地」），用 Gemini 理解畫面中的擊殺資訊，找出精彩時刻後用 MoviePy 自動剪成片段。',
        'tags': ['Python', 'Whisper', 'Gemini', 'MoviePy'],
        'links': [
            {'label': 'Video Demo', 'url': 'https://www.youtube.com/playlist?list=PL0O0jdKlmqapuJWKn0dLwUKFlICO1p7tu'},
            {'label': 'GitHub', 'url': 'https://github.com/yeega185/highlight-hunter'},
        ],
    },
    {
        'id': 'n8n-weekly-report',
        'keywords': ['n8n'],  # 回答裡出現這些字，才附上這個作品的連結（不用「週報」：雲端流程也有週報）
        'group': 'AI 應用',
        'name': 'n8n 週報自動化',
        'category': 'n8n · AI Workflow',
        'status': 'Shipped',
        'description': '用 n8n 串接 Google Sheets 與 Gemini：讀取工作紀錄、篩出本週資料，交給 Gemini 整理成週報（本週重點、完成事項、進行中、待處理、下週方向），再轉成 HTML 郵件自動寄出。已實際使用。',
        'tags': ['n8n', 'Google Sheets', 'Gemini', 'LLM', 'Email'],
        'links': [
            {'label': '流程與成品截圖', 'url': 'https://www.tasker.com.tw/workroom/yeegastudio/portfolio/230'},
        ],
    },
    # ---------- API 串接 ----------
    {
        'id': 'google-ads-monitor',
        'keywords': ['Google Ads'],  # 回答裡出現這些字，才附上這個作品的連結
        'group': 'API 串接',
        'name': 'Google Ads 廣告異常監控',
        'category': 'API 串接 · Custom Connector',
        'status': 'Prototype',
        'description': '用 Power Automate 自訂連接器串接 Google Ads API（OAuth 2.0），以 GAQL 查詢廣告活動、廣告群組與關鍵字成效，自動偵測花費為零、預算超支、點閱率波動、單次轉換成本過高四種異常，再用 GPT 產生繁體中文摘要寄出監控信。',
        'tags': ['Google Ads API', 'GAQL', 'OAuth 2.0', 'Custom Connector', 'Power Automate', 'GPT'],
        'links': [
            {'label': 'GitHub', 'url': 'https://github.com/yeega185/google-ads-custom-connector-power-automate'},
        ],
    },
    {
        'id': 'weather-bot',
        'keywords': ['天氣'],  # 回答裡出現這些字，才附上這個作品的連結
        'group': 'API 串接',
        'name': '天氣報表自動化',
        'category': 'API 串接 · Python',
        'status': 'Shipped',
        'description': '用 Python 呼叫 OpenWeatherMap API 取得各縣市天氣，整理成報表上傳 OneDrive；Power Automate 偵測檔案更新後自動備份，再以 Office Script 依縣市拆分工作表並加上日期。',
        'tags': ['Python', 'OpenWeatherMap API', 'requests', 'Power Automate', 'Office Scripts', 'OneDrive'],
        'links': [
            {'label': 'GitHub', 'url': 'https://github.com/yeega185/python-weather-bot'},
        ],
    },
    # ---------- Web App ----------
    {
        'id': 'triptab',
        'keywords': ['TripTab'],  # 回答裡出現這些字，才附上這個作品的連結
        'group': 'Web App',
        'name': 'TripTab｜旅遊記帳分帳',
        'category': 'Web App',
        'status': 'Shipped',
        'description': '出國旅遊不想再為算錢煩惱。多人一起記帳、即時計算與清楚分類，最後自動算出誰該付誰。已上線，有朋友在旅行中實際使用。',
        'tags': ['Firebase', 'JavaScript', 'PWA'],
        'links': [
            {'label': '網站', 'url': 'https://trip-tab.com'},
            {'label': '使用教學', 'url': 'https://www.youtube.com/playlist?list=PLNKu76ic6zwY'},
            {'label': '早期版本 Demo', 'url': 'https://youtu.be/C5127RB2j3c'},
        ],
    },
    {
        'id': 'lol-bp-simulator',
        'keywords': ['LOL BP', 'BP Simulator', 'BP 模擬器'],  # 回答裡出現這些字，才附上這個作品的連結
        'group': 'Web App',
        'name': 'LOL BP Simulator',
        'category': 'Interactive · Game Logic',
        'status': 'Prototype',
        'description': '模擬電競比賽的選角禁角（BP）流程。重點在即時連動與防呆邏輯，還原選角時的策略感。',
        'tags': ['JavaScript', 'Interactive'],
        'links': [
            {'label': '玩玩看', 'url': 'https://yeega185.github.io/lol-bp-simulator/'},
            {'label': 'GitHub', 'url': 'https://github.com/yeega185/lol-bp-simulator'},
        ],
    },
    # ---------- RPA 自動化 ----------
    {
        'id': 'pa-cloud-flow',
        'keywords': ['雲端流程'],  # 回答裡出現這些字，才附上這個作品的連結
        'group': 'RPA 自動化',
        'name': 'Power Automate 雲端流程',
        'category': 'RPA',
        'status': 'Demo',
        'description': '排程流程：每日把訂單同步到 SharePoint，成功時寄出確認信、有錯誤時寄出錯誤通知；另一個流程定時統計並產出週報。',
        'tags': ['Power Automate', 'SharePoint', 'Outlook', '排程'],
        'links': [
            {'label': 'C1 訂單同步', 'url': 'https://www.youtube.com/watch?v=72ps67lpqfM'},
            {'label': 'C1 錯誤通知', 'url': 'https://www.youtube.com/watch?v=8Zn2FiGBL04'},
            {'label': 'C2 週報統計', 'url': 'https://www.youtube.com/watch?v=ae1YZw33ptI'},
        ],
    },
    {
        'id': 'pad-desktop',
        'keywords': ['Power Automate Desktop', 'PAD'],  # 回答裡出現這些字，才附上這個作品的連結
        'group': 'RPA 自動化',
        'name': 'Power Automate Desktop',
        'category': 'RPA',
        'status': 'Demo',
        'description': '桌面自動化：自動處理 Excel 報表，以及自動填寫網頁申請單並匯出報表，減少重複的手動作業和人為錯誤。',
        'tags': ['Power Automate Desktop', 'RPA', 'Excel'],
        'links': [
            {'label': 'Excel 報表', 'url': 'https://www.youtube.com/watch?v=5RRkLylXXec'},
            {'label': 'D1 申請單', 'url': 'https://www.youtube.com/watch?v=CtFGtDLqh1E'},
        ],
    },
]
