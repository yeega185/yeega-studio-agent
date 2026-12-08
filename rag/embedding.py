# embedding：把文字轉成座標（一串數字），再算兩段文字的意思有多接近
import requests  # 網路工具，用來把文字送去給 Ollama

def embed(text):
    """把一段文字送到 Ollama 的翻譯座標櫃台，拿回 1024 個數字（這段文字的座標）。"""
    url = "http://localhost:11434/api/embed"  # 翻譯座標櫃台（不是聊天的 /api/chat）
    payload ={                                 # 交給櫃台的單子
        "model" : "qwen3-embedding:0.6b",      # 找 embedding 模型處理（不會聊天，只會轉座標）
        "input" : text,                        # 要轉換的文字；"input" 是官方規定的欄位名稱
    }
    response = requests.post(url, json=payload, timeout=60)  # 用 post「交」單子，最多等 60 秒
    data = response.json()                     # 把回傳的 JSON 轉成字典
    return data["embeddings"][0]               # 座標放在 embeddings 裡；只送一段，拿第 1 串

def similarity(a, b):
    """算兩組座標有多像：一對一相乘再加總，越接近 1 越像。
    Ollama 回傳的座標長度已經整理成 1，所以這樣算就等於餘弦相似度。"""
    total = 0                     # 計分板，從 0 開始
    for x, y in zip(a, b):        # zip 把兩串數字一對一配對，一次拿一對
        total = total + x * y     # 同方向相乘是正的（加分），反方向是負的（扣分）
    return total                  # 交出總分

# ---- 測試：意思接近的那組分數應該比較高 ----
# 注意：別的檔案 import 這個檔案時，下面這幾行也會跟著執行（之後要整理）
q = embed("會自動寄信通知的流程")                    # 假裝是訪客的問題
a = embed("成功時寄出確認信、有錯誤時寄出錯誤通知")  # Power Automate 雲端流程的說明（應該很像）
b = embed("模擬電競比賽的選角禁角流程")              # LOL BP Simulator 的說明（應該不像）
print("寄信 vs 確認信通知：", similarity(q, a))
print("寄信 vs 電競選角：", similarity(q, b))
