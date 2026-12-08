import json
from app.model import chat
from app.tools import get_project_by_id
from data.projects import PROJECTS

messages = [
    {"role":"system","content":"你是 Yeega Studio 的作品查詢助理，請用繁體中文回答，並且在回答作品資訊之前請一定要使用get_project_by_id 進行查詢，回答時需要附上作品相關連結，請勿自行推薦不符合的作品名稱"},
    {"role":"user","content":"請你介紹 Yeega Studio 的作品有哪寫？"}
]