"""FastAPI：對外提供 POST /api/ask，網站的聊天頁呼叫這支 API。

本機啟動：python3 -m fastapi dev app/main.py   → http://127.0.0.1:8000
環境變數：
    ALLOWED_ORIGINS   允許呼叫的網站，逗號分隔（預設 yeegastudio.com 與本機）
    RATE_PER_MINUTE   每個 IP 每分鐘最多幾次（預設 5）
    DAILY_LIMIT       全站每天最多幾次（預設 300），保護 LLM 費用
"""
import logging
import os
import time
from collections import defaultdict, deque
from pathlib import Path

import requests
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.agent import ask

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("agent")

ALLOWED_ORIGINS = os.environ.get(
    "ALLOWED_ORIGINS",
    "https://yeegastudio.com,https://www.yeegastudio.com,http://127.0.0.1:8000,http://localhost:8000",
).split(",")
RATE_PER_MINUTE = int(os.environ.get("RATE_PER_MINUTE", "5"))
DAILY_LIMIT = int(os.environ.get("DAILY_LIMIT", "300"))
WEB_DIR = Path(__file__).resolve().parent.parent / "web"

app = FastAPI(title="Yeega Studio Agent")
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


# ---------- 輸入與輸出格式（Pydantic） ----------
class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=300)


class Link(BaseModel):
    label: str
    url: str


class Source(BaseModel):
    id: str
    name: str
    group: str
    links: list[Link]


class AskResponse(BaseModel):
    answer: str
    sources: list[Source]
    steps: list[dict]


# ---------- 使用次數限制（記憶體內，單一執行個體適用） ----------
_recent_by_ip = defaultdict(deque)  # IP → 最近一分鐘的請求時間
_daily = {"date": "", "count": 0}


def _client_ip(request: Request):
    forwarded = request.headers.get("x-forwarded-for")  # Cloud Run 會帶上原始 IP
    return forwarded.split(",")[0].strip() if forwarded else (request.client.host if request.client else "unknown")


def _check_limits(ip):
    now = time.time()
    today = time.strftime("%Y-%m-%d")
    if _daily["date"] != today:
        _daily.update(date=today, count=0)
    if _daily["count"] >= DAILY_LIMIT:
        raise HTTPException(429, "今天的使用次數已達上限，請明天再試。")
    recent = _recent_by_ip[ip]
    while recent and now - recent[0] > 60:
        recent.popleft()
    if len(recent) >= RATE_PER_MINUTE:
        raise HTTPException(429, "問得有點快，請稍等一分鐘再試。")
    recent.append(now)
    _daily["count"] += 1


# ---------- API ----------
@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.post("/api/ask", response_model=AskResponse)
def api_ask(body: AskRequest, request: Request):
    ip = _client_ip(request)
    _check_limits(ip)
    started = time.time()
    try:
        result = ask(body.question.strip())
    except requests.exceptions.ConnectionError:
        log.exception("連不上模型服務")
        raise HTTPException(503, "模型服務暫時無法使用，請稍後再試。")
    except requests.exceptions.Timeout:
        log.exception("模型回應逾時")
        raise HTTPException(504, "模型回應太久，請再試一次。")
    except Exception:
        log.exception("處理問題時發生錯誤")
        raise HTTPException(500, "發生錯誤，請稍後再試。")
    log.info(
        "ask ok %.1fs tools=%s sources=%s",
        time.time() - started,
        [s["tool"] for s in result["steps"]],
        [s["id"] for s in result["sources"]],
    )
    return result


# 本機測試用：/ 顯示聊天頁（正式網站的頁面放在 Cloudflare Pages）
if WEB_DIR.exists():
    app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web")
