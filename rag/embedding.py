"""embedding：把文字轉成向量（一串數字），並計算兩段文字的意思有多接近。

支援兩個供應商，用 .env 的 EMBED_PROVIDER 切換：
    ollama  本機 Ollama（預設模型 qwen3-embedding:0.6b）
    openai  OpenAI（預設模型 text-embedding-3-small）
不同模型的向量不能互相比較，所以搜尋資料依模型名稱分開存（見 rag/ingest.py）。
"""
import os

import requests
from dotenv import load_dotenv

load_dotenv()

EMBED_PROVIDER = os.environ.get("EMBED_PROVIDER", "ollama")
_DEFAULT_MODELS = {"ollama": "qwen3-embedding:0.6b", "openai": "text-embedding-3-small"}
EMBED_MODEL = os.environ.get("EMBED_MODEL", _DEFAULT_MODELS.get(EMBED_PROVIDER, ""))
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")


def embed_many(texts):
    """一次把多段文字轉成向量，回傳的順序與輸入相同。"""
    if EMBED_PROVIDER == "openai":
        from openai import OpenAI

        api_key = os.environ.get("OPENAI_API_KEY", "").strip()  # 去掉貼上時可能多帶的換行或空白
        response = OpenAI(api_key=api_key, timeout=60).embeddings.create(model=EMBED_MODEL, input=texts)
        vectors = [item.embedding for item in sorted(response.data, key=lambda d: d.index)]
    elif EMBED_PROVIDER == "ollama":
        payload = {"model": EMBED_MODEL, "input": texts}
        response = requests.post(f"{OLLAMA_URL}/api/embed", json=payload, timeout=120)
        response.raise_for_status()  # 4xx／5xx 直接報錯，不要默默回傳空結果
        vectors = response.json()["embeddings"]
    else:
        raise ValueError(f"不支援的 EMBED_PROVIDER：{EMBED_PROVIDER}（可用 ollama、openai）")
    if len(vectors) != len(texts):
        raise RuntimeError(f"送出 {len(texts)} 段文字，只拿回 {len(vectors)} 個向量")
    return vectors


def embed(text):
    """把一段文字轉成向量。"""
    return embed_many([text])[0]


def similarity(a, b):
    """兩個向量一對一相乘再加總。
    兩家回傳的向量長度都是 1（Ollama 官方文件說明；OpenAI 實測 0.9999），所以這個值等於餘弦相似度。"""
    return sum(x * y for x, y in zip(a, b))


if __name__ == "__main__":
    # 直接執行時才跑的測試：python -m rag.embedding
    q = embed("會自動寄信通知的流程")
    a = embed("成功時寄出確認信、有錯誤時寄出錯誤通知")
    b = embed("模擬電競比賽的選角禁角流程")
    print(f"模型：{EMBED_PROVIDER} / {EMBED_MODEL}，向量長度：{len(q)}")
    print(f"寄信 vs 確認信通知：{similarity(q, a):.3f}")
    print(f"寄信 vs 電競選角：  {similarity(q, b):.3f}")
