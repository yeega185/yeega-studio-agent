# Cloud Run 用的映像檔：只放執行需要的程式與資料（.env、notes、練習檔不會被複製進來）
FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /srv

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app/ app/
COPY rag/ rag/
COPY data/ data/
# 聊天頁只放在 yeegastudio.com（Cloudflare Pages），Cloud Run 只提供 API，所以不複製 web/

# 雲端版使用 OpenAI；API Key 由 Cloud Run 從 Secret Manager 以環境變數 OPENAI_API_KEY 提供
ENV LLM_PROVIDER=openai \
    EMBED_PROVIDER=openai

# Cloud Run 會用 PORT 環境變數告訴程式要聽哪個埠（預設 8080）
CMD ["sh", "-c", "fastapi run app/main.py --host 0.0.0.0 --port ${PORT:-8080}"]
