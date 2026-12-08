# import requests
# response = requests.get("http://localhost:11434")
# print(response.status_code)
# print(response.text)
# # 1. 要送到哪個網址
# url = "http://localhost:11434/api/chat"

# # 2. 要送的內容（照 curl 指令 -d 後面的 JSON 抄）
# payload = {
#     "model": "qwen3:4b-instruct",
#     "messages": [{"role": "user", "content": "用一句繁體中文自我介紹"}],
#     "stream": False,
# }

# # 3. 送出請求，最多等 60 秒
# response = requests.post(url, json=payload, timeout=60)
# print(response.text)
# # 4. 把回傳的 JSON 轉成 Python 字典
# data = response.json()

# print(type(response.text))
# print(type(data))
# # 5. 印出模型的回答
# print(data["message"]["content"])
import requests
from app.tools import LOOKUP_TOOL

def chat(messages):                                  
    url = "http://localhost:11434/api/chat"          
    payload = {                                     
        "model": "qwen3:4b-instruct",
        "messages": messages,                       
        "stream": False,
        "tools": [LOOKUP_TOOL]
    }
    response = requests.post(url, json=payload, timeout=60)   
    data = response.json()                           
    return data["message"]                           