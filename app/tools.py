"""提供給 LLM 的工具：工具說明書（JSON Schema）＋參數驗證（Pydantic）＋執行對照表（Tool Executor）。

兩個工具讓模型自己選：
- search_projects：訪客描述需求或問作品細節 → 語意搜尋卡片與 README 段落
- list_projects：訪客問某一類有哪些作品 → 依分類列出
"""
import json
from typing import Literal

from pydantic import BaseModel, Field, ValidationError

from data.projects import PROJECTS
from rag.search import search


# ---------- 參數格式（Pydantic）：模型送來的參數先驗證，不合格就不執行 ----------
class SearchProjectsArgs(BaseModel):
    query: str = Field(
        min_length=1,
        max_length=200,
        description="訪客的需求或問題。請直接使用訪客原本的完整句子，不要縮成關鍵字（短關鍵字搜尋較不準）。",
    )


class ListProjectsArgs(BaseModel):
    group: Literal["AI 應用", "API 串接", "Web App", "RPA 自動化"] = Field(
        description="作品分類：AI 應用（串接 AI 模型）、API 串接、Web App（網頁應用）、RPA 自動化（Power Automate 流程）"
    )


def _tool(name, description, args_model):
    # 工具說明書的 JSON Schema 由 Pydantic model 產生：說明書和驗證規則只寫一次。
    # 這裡是中立格式，各供應商的外層包裝由 app/model.py 處理
    return {"name": name, "description": description, "parameters": args_model.model_json_schema()}


TOOLS = [
    _tool(
        "search_projects",
        "語意搜尋 Yeega Studio 的公開作品（作品卡片與 GitHub README 段落）。訪客描述需求、問某個作品的細節時使用。沒有相關內容時回傳空結果。",
        SearchProjectsArgs,
    ),
    _tool(
        "list_projects",
        "依分類列出 Yeega Studio 的作品。只有訪客明確問「有哪些 AI／API／Web App／RPA 作品」時才使用；"
        "訪客描述自己的需求或困擾時不要用這個工具，改用 search_projects。",
        ListProjectsArgs,
    ),
]


# ---------- 執行函式 ----------
def _card(project):
    return {
        "project_id": project["id"],
        "project_name": project["name"],
        "group": project["group"],
        "status": project["status"],
        "source": "作品卡片",
        "text": f"{project['description']} 技術：{'、'.join(project['tags'])}",
        "link_labels": [link["label"] for link in project["links"]],
    }


def run_search_projects(args):
    results = search(args.query)
    if not results:
        return {
            "results": [],
            "hint": (
                "沒有相關的作品片段。請判斷：問題跟作品集無關（例如餐廳、天氣）→ 說明只能回答作品相關的問題；"
                "需求籠統（例如想提升效率）→ 先問一個釐清問題；需求明確 → 回答目前公開作品中沒有找到。"
            ),
        }
    # 給模型看的內容不放網址（連結由系統附在回答下方），只告訴它有哪些連結可以引導
    return {
        "results": [
            {
                "project_id": r["project_id"],
                "project_name": r["project_name"],
                "group": r["group"],
                "status": r["status"],
                "source": r["source"],
                "text": r["text"],
                "link_labels": [link["label"] for link in r["links"]],
            }
            for r in results
        ]
    }


def run_list_projects(args):
    return {"results": [_card(p) for p in PROJECTS if p["group"] == args.group]}


# ---------- Tool Executor：工具名稱 → (參數格式, 執行函式) ----------
REGISTRY = {
    "search_projects": (SearchProjectsArgs, run_search_projects),
    "list_projects": (ListProjectsArgs, run_list_projects),
}


def execute_tool(name, raw_args):
    """執行模型要求的工具。回傳 (給模型看的文字, 結果 dict)；出錯時回傳錯誤訊息讓模型知道。"""
    if name not in REGISTRY:
        error = {"error": f"沒有名為 {name} 的工具，可用的工具：{', '.join(REGISTRY)}"}
        return json.dumps(error, ensure_ascii=False), error
    args_model, function = REGISTRY[name]
    try:
        args = args_model.model_validate(raw_args or {})
    except ValidationError as exc:
        error = {"error": f"參數格式不正確：{exc.errors()[0]['msg']}"}
        return json.dumps(error, ensure_ascii=False), error
    result = function(args)
    return json.dumps(result, ensure_ascii=False), result
