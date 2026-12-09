"""呼叫 LLM。目前使用本機 Ollama；模型與網址可用環境變數切換：
    OLLAMA_URL  預設 http://localhost:11434
    LLM_MODEL   預設 qwen3:4b-instruct
"""
import os

import requests

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
LLM_MODEL = os.environ.get("LLM_MODEL", "qwen3:4b-instruct")
TIMEOUT_SECONDS = 60


def chat(messages, tools=None):
    """送出整串對話，回傳模型這一輪的訊息（可能是回答，也可能是要求呼叫工具）。"""
    payload = {
        "model": LLM_MODEL,
        "messages": messages,
        "stream": False,
        "options": {"temperature": 0.3},  # 降低隨機性，讓同一個問題的回答比較穩定
    }
    if tools:
        payload["tools"] = tools
    response = requests.post(f"{OLLAMA_URL}/api/chat", json=payload, timeout=TIMEOUT_SECONDS)
    response.raise_for_status()
    return response.json()["message"]
