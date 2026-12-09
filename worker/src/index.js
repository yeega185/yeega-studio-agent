// api.yeegastudio.com 的轉送程式（Cloudflare Worker）
//
// 為什麼需要它：
//   Cloudflare 免費方案不能把網域直接轉到 *.run.app（改寫目標主機名稱只有企業版能用），
//   所以由 Worker 接下網站的請求，再自己呼叫 Cloud Run。
//   轉送時加上只有 Worker 和 Cloud Run 知道的暗號（X-Proxy-Secret），
//   直接連 run.app、沒帶暗號的請求會被 Cloud Run 拒絕。
//
// 加密變數（wrangler secret，不寫在程式或設定檔裡）：
//   ORIGIN_URL    Cloud Run 的網址
//   PROXY_SECRET  暗號，和 Cloud Run 的 PROXY_SECRET 相同

const ALLOWED_PATHS = new Set(["/api/ask", "/api/health"]); // 只轉送這兩個路徑
const MAX_BODY_BYTES = 8 * 1024; // 問題最多 300 字，加上驗證 token 也遠小於 8 KB

function jsonError(status, detail) {
  return new Response(JSON.stringify({ detail }), {
    status,
    headers: { "content-type": "application/json; charset=utf-8" },
  });
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (!ALLOWED_PATHS.has(url.pathname)) {
      return jsonError(404, "Not Found");
    }
    if (!env.ORIGIN_URL || !env.PROXY_SECRET) {
      return jsonError(503, "服務尚未設定完成，請稍後再試。"); // 加密變數沒設好就不轉送
    }
    const length = Number(request.headers.get("content-length") || 0);
    if (length > MAX_BODY_BYTES) {
      return jsonError(413, "內容太長。");
    }

    const target = new URL(url.pathname + url.search, env.ORIGIN_URL);
    const headers = new Headers(request.headers);
    headers.delete("host"); // 主機名稱由目標網址決定
    headers.set("X-Proxy-Secret", env.PROXY_SECRET); // 瀏覽器自己帶的同名 header 會被覆蓋
    headers.set("X-Visitor-IP", request.headers.get("CF-Connecting-IP") || ""); // 讓後端依訪客 IP 限流

    const init = { method: request.method, headers, redirect: "manual" };
    if (request.method !== "GET" && request.method !== "HEAD") {
      init.body = request.body;
    }

    try {
      return await fetch(target, init); // 後端的回應（含 CORS header）原樣回傳給瀏覽器
    } catch (err) {
      console.error("轉送到 Cloud Run 失敗", err);
      return jsonError(502, "連不上伺服器，請稍後再試。");
    }
  },
};
