"""Agent 主流程：問模型 → 模型選工具並執行 → 結果交回 → 直到模型給出回答（最多 MAX_STEPS 輪）。

直接測試：python3 -m app.agent "跟朋友出國分帳好麻煩"
"""
import re
import sys

from app.model import chat
from app.tools import TOOLS, execute_tool
from data.projects import PROJECTS

PROJECTS_BY_ID = {p["id"]: p for p in PROJECTS}

MAX_STEPS = 4  # 最多問模型幾輪，避免模型一直搜尋停不下來

SYSTEM_PROMPT = """你是 Yeega Studio 作品集網站的作品助理，用繁體中文、簡潔口語地回答訪客，稱呼訪客一律用「你」。

作品分成四類：AI 應用、API 串接、Web App、RPA 自動化。

規則：
1. 每個問題都先用工具查資料再回答：
   - 明確問某一類有哪些作品（例如「有哪些串接 AI 模型的作品」）→ 呼叫 list_projects。
   - 其他情況（描述需求或困擾、問某個作品的細節）→ 呼叫 search_projects，直接用訪客的完整句子搜尋。
   只能根據工具結果回答，不要補充結果裡沒有的功能、技術或成效。
2. 搜尋結果不一定都相關，只介紹真的符合訪客需求的作品；都不符合時，當作沒有找到。
3. 沒有找到相關作品時：
   - 跟 Yeega Studio 作品無關的問題（例如餐廳、天氣）→ 簡短說明你只能回答作品相關的問題。
   - 需求很籠統（例如「我想提升效率」）→ 先問一個具體的釐清問題，可以用四個作品分類舉例。
   - 需求明確 → 直接說目前公開作品中沒有找到相關作品，不要推薦其他作品。
4. 回答中不要寫網址或超連結。
5. 訪客追問搜尋結果裡沒有的細節時，說明目前資料沒有提到，建議看 Demo 影片，或透過網站的 Contact 頁聯絡。"""


def ask(question):
    """回答一個問題。回傳 {"answer": 回答, "sources": 相關作品與連結, "steps": 工具呼叫紀錄}。"""
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": question},
    ]
    steps = []
    sources = {}  # project_id → {id, name, group, links}，依出現順序
    used_tool = False

    for _ in range(MAX_STEPS):
        reply = chat(messages, tools=TOOLS)
        calls = reply.get("tool_calls") or []
        if not calls and not used_tool:
            # 防呆：模型沒搜尋就想直接回答（可能憑印象亂編）→ 丟掉這次回答，
            # 由程式用訪客原句代為搜尋，再讓模型根據結果回答
            calls = [{"function": {"name": "search_projects", "arguments": {"query": question}}}]
            reply = {"role": "assistant", "content": "", "tool_calls": calls}
        messages.append(reply)
        if not calls:
            answer = clean_answer(reply.get("content", ""))
            return {"answer": answer, "sources": mentioned_sources(sources, answer), "steps": steps}
        used_tool = True

        for call in calls:
            function = call.get("function", {})
            name = function.get("name", "")
            content, result = execute_tool(name, function.get("arguments"))
            hits = result.get("results", [])
            steps.append({
                "tool": name,
                "arguments": function.get("arguments"),
                "hits": [{"project": h["project_name"], "source": h["source"]} for h in hits],
                "error": result.get("error"),
            })
            for hit in hits:
                project = PROJECTS_BY_ID[hit["project_id"]]
                sources.setdefault(project["id"], {
                    "id": project["id"], "name": project["name"], "group": project["group"], "links": project["links"],
                })
            messages.append({"role": "tool", "tool_name": name, "content": content})

    # 超過最大輪數還沒給出回答
    return {
        "answer": "抱歉，這個問題我沒辦法順利找到答案，可以換個方式描述你的需求嗎？",
        "sources": list(sources.values()),
        "steps": steps,
    }


def mentioned_sources(sources, answer):
    """只附上回答裡真的有提到的作品連結（工具找到、但模型判斷不相關的作品不附）。"""
    return [
        source for source in sources.values()
        if any(keyword in answer for keyword in PROJECTS_BY_ID[source["id"]]["keywords"])
    ]


def clean_answer(text):
    """拿掉模型自己寫的連結與網址（可能寫錯或亂編），正確連結由系統另外附上。"""
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)  # [文字](網址) → 文字
    text = re.sub(r"\[([^\]]+)\]", r"\1", text)            # 殘留的 [文字] → 文字
    text = re.sub(r"https?://\S+", "", text)               # 單獨出現的網址
    text = re.sub(r"[（(][^）)]*系統[^）)]*[）)]", "", text)  # 模型照念規則的括號說明
    return text.strip()


if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) or "跟朋友出國，每次算誰該付多少錢都好麻煩"
    result = ask(question)
    print("問：", question)
    for step in result["steps"]:
        print("  🔍", step["tool"], step["arguments"], "→", step["hits"] or step["error"] or "沒有結果")
    print("答：", result["answer"])
    for source in result["sources"]:
        print("  🔗", source["name"], "｜", "、".join(link["label"] for link in source["links"]))
