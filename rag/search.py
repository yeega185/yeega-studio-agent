"""語意搜尋：問題 → 向量 → 跟搜尋資料（data/index-<模型>.json）裡每一片算相似度 → 回傳最相關的幾片。"""
import json
from functools import lru_cache

from data.projects import PROJECTS
from rag.embedding import EMBED_MODEL, embed, similarity
from rag.ingest import INDEX_PATH

# 分數門檻依 embedding 模型各自校準（python -m rag.search 印出校準題目的分數）：
#   min_score：及格線，低於這個分數的片段不採用
#   project_gap：作品的最高分要跟第 1 名差在這個範圍內才算相關，避免剛好過線的不相關作品混進來
THRESHOLDS = {
    # 完整句子：相關 0.55～0.76、需求模糊約 0.43、不相關 0.37～0.42；RPA 作品（只有一句卡片說明）約 0.49
    # 短關鍵字分數較不穩（「區塊鏈」0.48、「寄信通知」0.38），所以要求用完整句子搜尋
    "qwen3-embedding:0.6b": {"min_score": 0.45, "project_gap": 0.1},
    # 相關 0.45～0.67、需求模糊 0.37、不相關 0.21～0.27（分得比本機模型開）；
    # 「寄信通知」：雲端流程 0.52 vs 天氣報表 0.44（不相關，要擋）；「Excel 報表」：兩個作品只差 0.014（都相關）
    "text-embedding-3-small": {"min_score": 0.40, "project_gap": 0.07},
}
MIN_SCORE = THRESHOLDS[EMBED_MODEL]["min_score"]
PROJECT_GAP = THRESHOLDS[EMBED_MODEL]["project_gap"]
PROJECTS_BY_ID = {p["id"]: p for p in PROJECTS}


@lru_cache(maxsize=1)
def load_index():
    """讀取搜尋資料（只讀一次，之後用記憶體裡的）。"""
    if not INDEX_PATH.exists():
        raise FileNotFoundError(f"找不到 {INDEX_PATH.name}，請先執行 python -m rag.ingest")
    index = json.loads(INDEX_PATH.read_text(encoding="utf-8"))
    if index["embed_model"] != EMBED_MODEL:
        raise RuntimeError(
            f"{INDEX_PATH.name} 用 {index['embed_model']} 建立，現在設定是 {EMBED_MODEL}，"
            "向量不能混用，請重新執行 python3 -m rag.ingest"
        )
    return index["items"]


def score_all(query):
    """回傳每一片的分數，由高到低。"""
    query_vector = embed(query)
    scored = [(similarity(query_vector, item["vector"]), item) for item in load_index()]
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return scored


def search(query, top_k=5):
    """回傳最相關的片段（最多 top_k 片），附上所屬作品的名稱、狀態與連結。
    沒有任何片段過及格線時回傳空的 list。"""
    scored = score_all(query)
    if not scored or scored[0][0] < MIN_SCORE:
        return []

    # 先挑「作品」：每個作品取最高分，跟第 1 名差在 PROJECT_GAP 內的作品才算相關
    best_by_project = {}
    for score, item in scored:
        best_by_project.setdefault(item["project_id"], score)
    cutoff = max(MIN_SCORE, scored[0][0] - PROJECT_GAP)
    relevant = {pid for pid, best in best_by_project.items() if best >= cutoff}

    # 再從相關作品裡取分數過及格線的片段（卡片＋README 段落），依分數排序
    results = []
    for score, item in scored:
        if len(results) >= top_k or score < MIN_SCORE:
            break
        if item["project_id"] not in relevant:
            continue
        project = PROJECTS_BY_ID[item["project_id"]]
        results.append({
            "project_id": project["id"],
            "project_name": project["name"],
            "group": project["group"],
            "status": project["status"],
            "source": "作品卡片" if item["kind"] == "card" else f"README：{item['title']}",
            "text": item["text"],
            "links": project["links"],
            "score": round(score, 3),
        })
    return results


if __name__ == "__main__":
    # 校準用：印出每個問題的前 5 名分數
    questions = [
        "每週手工整理 Excel 報表很花時間，有相關作品嗎？",
        "會自動寄信通知的流程",
        "跟朋友出國，每次算誰該付多少錢都好麻煩",
        "有做過影像辨識的作品嗎？",
        "Highlight Hunter 用什麼技術？",
        "TripTab 怎麼在本機執行？",
        "BP 模擬器的英雄資料從哪裡來？",
        "我想提升效率",
        "有做過區塊鏈的作品嗎？",
        "你會做手機 App 嗎？",
        "推薦我一間好吃的拉麵店",
    ]
    for q in questions:
        print(f"\n問題：{q}")
        for score, item in score_all(q)[:5]:
            print(f"  {score:.3f}  {item['project_id']:18} {item['kind']:6} {item['title'][:24]}")
