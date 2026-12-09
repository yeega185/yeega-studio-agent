"""embedding：把文字轉成向量（一串數字），並計算兩段文字的意思有多接近。

目前使用本機 Ollama；模型與網址可用環境變數切換：
    OLLAMA_URL   預設 http://localhost:11434
    EMBED_MODEL  預設 qwen3-embedding:0.6b
"""
import os

import requests

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
EMBED_MODEL = os.environ.get("EMBED_MODEL", "qwen3-embedding:0.6b")


def embed_many(texts):
    """一次把多段文字轉成向量，回傳的順序與輸入相同。"""
    payload = {"model": EMBED_MODEL, "input": texts}
    response = requests.post(f"{OLLAMA_URL}/api/embed", json=payload, timeout=120)
    response.raise_for_status()  # 4xx／5xx 直接報錯，不要默默回傳空結果
    vectors = response.json()["embeddings"]
    if len(vectors) != len(texts):
        raise RuntimeError(f"送出 {len(texts)} 段文字，只拿回 {len(vectors)} 個向量")
    return vectors


def embed(text):
    """把一段文字轉成向量。"""
    return embed_many([text])[0]


def similarity(a, b):
    """兩個向量一對一相乘再加總。
    Ollama /api/embed 回傳的向量已經 L2 正規化（長度為 1），所以這個值就等於餘弦相似度。"""
    return sum(x * y for x, y in zip(a, b))


if __name__ == "__main__":
    # 直接執行時才跑的測試：python3 -m rag.embedding
    q = embed("會自動寄信通知的流程")
    a = embed("成功時寄出確認信、有錯誤時寄出錯誤通知")
    b = embed("模擬電競比賽的選角禁角流程")
    print(f"向量長度：{len(q)}")
    print(f"寄信 vs 確認信通知：{similarity(q, a):.3f}")
    print(f"寄信 vs 電競選角：  {similarity(q, b):.3f}")
