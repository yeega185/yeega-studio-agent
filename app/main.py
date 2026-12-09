"""FastAPI：對外提供 POST /api/ask，網站的聊天頁呼叫這支 API。

本機啟動：python3 -m fastapi dev app/main.py   → http://127.0.0.1:8000
環境變數：
    ALLOWED_ORIGINS     允許呼叫的網站，逗號分隔（預設 yeegastudio.com 與本機）
    RATE_PER_MINUTE     每個 IP 每分鐘最多幾次（預設 5）
    DAILY_LIMIT         全站每天最多幾題（預設 150），保護 LLM 費用
                        注意：計數存在記憶體，伺服器重啟會歸零、多台各算各的，是軟性上限；硬上限靠 OpenAI／Cloud Run 支出上限
    PROXY_SECRET        暗號：有設定時，只接受 Cloudflare Worker 轉送過來（帶 X-Proxy-Secret）的請求
    TURNSTILE_SECRET    Turnstile 伺服器金鑰：有設定時，提問前要通過真人驗證
    TURNSTILE_HOSTNAME  選填：驗證結果的網域必須是這個（正式環境填 yeegastudio.com）
    PASS_TTL_SECONDS    通行證有效秒數（預設 180）：閒置超過這段時間才要重新做真人驗證
    本機開發 PROXY_SECRET／TURNSTILE_SECRET 都不設定，就跟原本一樣可以直接測試。

真人驗證與通行證：
    Turnstile token 只能用一次 → 若每題都驗證，被 Cloudflare 判定可疑的訪客會每題都要勾選。
    改成：第一次用 Turnstile token 驗證 → 回答時附上「通行證」（HMAC 簽章、綁訪客 IP、180 秒有效）
    → 之後的提問帶通行證即可，每次回答都換一張新的（從最後一次提問重新計時）→ 閒置超過 180 秒才重新驗證。

上線後的請求路徑：
    瀏覽器 → api.yeegastudio.com（Cloudflare Worker，加上暗號與訪客 IP）→ Cloud Run（這支程式）
"""
import hashlib
import hmac
import logging
import os
import time
from collections import defaultdict, deque
from pathlib import Path

import requests
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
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
DAILY_LIMIT = int(os.environ.get("DAILY_LIMIT", "150"))
PROXY_SECRET = os.environ.get("PROXY_SECRET", "").strip()
TURNSTILE_SECRET = os.environ.get("TURNSTILE_SECRET", "").strip()
TURNSTILE_HOSTNAME = os.environ.get("TURNSTILE_HOSTNAME", "").strip()
SITEVERIFY_URL = "https://challenges.cloudflare.com/turnstile/v0/siteverify"
PASS_TTL_SECONDS = int(os.environ.get("PASS_TTL_SECONDS", "180"))
# 通行證的簽章金鑰：由 Turnstile 伺服器金鑰衍生，不用另外管理一把 Secret
_PASS_KEY = hashlib.sha256(("agent-pass-v1:" + TURNSTILE_SECRET).encode("utf-8")).digest()
WEB_DIR = Path(__file__).resolve().parent.parent / "web"

app = FastAPI(title="Yeega Studio Agent")
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


# ---------- 暗號檢查：沒經過 Cloudflare Worker 的請求一律拒絕 ----------
# 這個 middleware 比 CORS 晚加入，所以排在最外層、最先執行
@app.middleware("http")
async def require_proxy_secret(request: Request, call_next):
    if PROXY_SECRET:
        given = request.headers.get("x-proxy-secret", "")
        # compare_digest：比對時間不會因為「前幾個字對了」而變長，避免被逐字猜出暗號
        if not hmac.compare_digest(given.encode("utf-8"), PROXY_SECRET.encode("utf-8")):
            return JSONResponse({"detail": "Forbidden"}, status_code=403)
    return await call_next(request)


# ---------- 輸入與輸出格式（Pydantic） ----------
class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=300)
    # Turnstile token 官方上限 2048 字元；本機沒開 Turnstile 時可以不帶
    turnstile_token: str | None = Field(default=None, max_length=2048)
    # 上一次回答附上的通行證；有效時不用再做真人驗證
    pass_token: str | None = Field(default=None, max_length=100)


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
    pass_token: str | None = None  # 下一題用的通行證（沒開 Turnstile 時是 None）
    pass_ttl: int | None = None    # 通行證有效秒數，前端用來判斷何時要重新驗證


# ---------- 使用次數限制（記憶體內，單一執行個體適用） ----------
_recent_by_ip = defaultdict(deque)  # IP → 最近一分鐘的請求時間
_daily = {"date": "", "count": 0}


def _client_ip(request: Request):
    # 經過 Worker 時，Cloud Run 看到的來源是 Cloudflare 的機器，訪客 IP 由 Worker 放在 X-Visitor-IP
    # （只有暗號正確的請求才走到這裡，所以這個 header 可以相信）
    if PROXY_SECRET:
        visitor = request.headers.get("x-visitor-ip", "").strip()
        if visitor:
            return visitor
    forwarded = request.headers.get("x-forwarded-for")  # 直接連 Cloud Run 時，會帶上原始 IP
    return forwarded.split(",")[0].strip() if forwarded else (request.client.host if request.client else "unknown")


def _check_ip_rate(ip):
    """每個 IP 每分鐘的上限：先擋，連驗證都還沒做就拒絕太頻繁的請求。"""
    now = time.time()
    recent = _recent_by_ip[ip]
    while recent and now - recent[0] > 60:
        recent.popleft()
    if len(recent) >= RATE_PER_MINUTE:
        raise HTTPException(429, "問得有點快，請稍等一分鐘再試。")
    recent.append(now)


def _count_daily():
    """全站每日上限：通過真人驗證才計入，避免機器人把當天額度用光。"""
    today = time.strftime("%Y-%m-%d")
    if _daily["date"] != today:
        _daily.update(date=today, count=0)
    if _daily["count"] >= DAILY_LIMIT:
        raise HTTPException(429, "今天的使用次數已達上限，請明天再試。")
    _daily["count"] += 1


# ---------- Turnstile 真人驗證（官方規定一定要在伺服器端呼叫 Siteverify） ----------
def _verify_turnstile(token, ip):
    if not TURNSTILE_SECRET:
        return  # 本機開發沒設定金鑰：略過
    if not token:
        raise HTTPException(403, "請先完成真人驗證再送出。")
    payload = {"secret": TURNSTILE_SECRET, "response": token}
    if ip and ip != "unknown":
        payload["remoteip"] = ip
    try:
        resp = requests.post(SITEVERIFY_URL, data=payload, timeout=10)  # 官方範例用 10 秒逾時
        result = resp.json()
    except (requests.exceptions.RequestException, ValueError):
        log.exception("Turnstile 驗證服務連線失敗")
        raise HTTPException(503, "驗證服務暫時無法使用，請稍後再試。")
    if not result.get("success"):
        # token 只能用一次、5 分鐘內有效；過期或重複使用會是 timeout-or-duplicate
        log.warning("turnstile failed codes=%s", result.get("error-codes"))
        raise HTTPException(403, "真人驗證沒有通過，請再送出一次；仍失敗請重新整理頁面。")
    if TURNSTILE_HOSTNAME and result.get("hostname") != TURNSTILE_HOSTNAME:
        log.warning("turnstile hostname mismatch: %s", result.get("hostname"))
        raise HTTPException(403, "真人驗證沒有通過，請重新整理頁面再試。")


# ---------- 通行證：通過真人驗證後，一段時間內不用再驗證 ----------
# 格式：「到期時間.簽章」；簽章＝HMAC(金鑰, 到期時間|訪客 IP)
# → 改到期時間或換到別的 IP，簽章就對不上；伺服器不用記任何狀態，重啟或多台也都能驗
def _sign_pass(expires, ip):
    return hmac.new(_PASS_KEY, f"{expires}|{ip}".encode("utf-8"), hashlib.sha256).hexdigest()


def _make_pass(ip):
    expires = int(time.time()) + PASS_TTL_SECONDS
    return f"{expires}.{_sign_pass(expires, ip)}"


def _pass_is_valid(pass_token, ip):
    if not pass_token or "." not in pass_token:
        return False
    expires_text, signature = pass_token.split(".", 1)
    if not expires_text.isdigit() or int(expires_text) < time.time():
        return False  # 格式不對或已過期
    expected = _sign_pass(int(expires_text), ip)
    return hmac.compare_digest(signature.encode("utf-8"), expected.encode("utf-8"))


# ---------- API ----------
@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.post("/api/ask", response_model=AskResponse)
def api_ask(body: AskRequest, request: Request):
    ip = _client_ip(request)
    _check_ip_rate(ip)
    # 有有效通行證就跳過真人驗證；沒有（第一次、閒置過久、換了網路）才用 Turnstile token 驗證
    if not (TURNSTILE_SECRET and _pass_is_valid(body.pass_token, ip)):
        _verify_turnstile(body.turnstile_token, ip)
    _count_daily()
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
    if TURNSTILE_SECRET:
        # 每次回答都換一張新的通行證 → 有效時間從「最後一次提問」重新計算
        result = {**result, "pass_token": _make_pass(ip), "pass_ttl": PASS_TTL_SECONDS}
    return result


# 本機測試用：/ 顯示聊天頁（正式網站的頁面放在 Cloudflare Pages）
if WEB_DIR.exists():
    app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web")
