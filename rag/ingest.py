"""匯入程式：作品卡片＋GitHub README → 清理 → 切片 → 算向量 → 存成 data/index-<模型>.json

只在作品或 README 更新時執行：
    python3 -m rag.ingest
"""
import json
import time
from pathlib import Path

import requests

from data.projects import PROJECTS
from rag.embedding import EMBED_MODEL, embed_many

GITHUB_USER = "yeega185"
ROOT = Path(__file__).resolve().parent.parent
# 不同 embedding 模型的向量不能混用 → 每個模型一個檔案（例：index-text-embedding-3-small.json）
INDEX_PATH = ROOT / "data" / f"index-{EMBED_MODEL.replace(':', '-').replace('/', '-')}.json"
MIN_CHARS = 50  # 太短的片段（例如只有標題的「簡介」）搜尋價值低，直接丟掉

# 作品 ID → 公開 GitHub repo（沒有 repo 的作品只用卡片）
# 注意：本專案（yeega-studio-agent）只用卡片，不匯入自己的 README——
# README 裡有提到其他作品的範例問題，匯入後會汙染其他作品的搜尋結果（評估 13/16 時發現）
PROJECT_REPOS = {
    "highlight-hunter": "highlight-hunter",
    "google-ads-monitor": "google-ads-custom-connector-power-automate",
    "weather-bot": "python-weather-bot",
    "triptab": "Trip-cost-splitting",
    "lol-bp-simulator": "lol-bp-simulator",
}
LOCAL_README_REPOS = {"yeega-studio-agent"}  # 本專案的 README 直接讀本機檔案（repo 公開前 API 讀不到）


def fetch_readme(repo):
    """拿某個 repo 的 README，回傳純文字。"""
    if repo in LOCAL_README_REPOS:
        return (ROOT / "README.md").read_text(encoding="utf-8")
    url = f"https://api.github.com/repos/{GITHUB_USER}/{repo}/readme"
    headers = {"Accept": "application/vnd.github.raw+json"}  # 官方規定：直接回傳純文字
    response = requests.get(url, headers=headers, timeout=60)
    response.raise_for_status()
    return response.text


def clean(text):
    """資料清理：拿掉 README 上的徽章（![...] 開頭的行），避免干擾意思比對。"""
    kept = []
    for line in text.split("\n"):
        if line.startswith("!["):
            continue
        kept.append(line)
    return "\n".join(kept)


def split_sections(text):
    """切片：遇到 ## 標題就剪一刀，回傳 [{"title": 標題, "text": 內容}, ...]。"""
    sections = []
    title = "簡介"  # 第一個 ## 之前的內容
    lines = []
    for line in text.split("\n"):
        if line.startswith("## "):
            sections.append({"title": title, "text": "\n".join(lines).strip()})
            title = line[3:].strip()
            lines = []
        else:
            lines.append(line)
    sections.append({"title": title, "text": "\n".join(lines).strip()})  # 最後一段
    return [s for s in sections if s["text"]]


def card_text(project):
    """作品卡片要拿來比對的文字：分類＋名稱＋類別＋說明＋技術（連結、狀態不參與比對）。"""
    tags = "、".join(project["tags"])
    return f"{project['group']}作品：{project['name']}。{project['category']}。{project['description']} 技術：{tags}"


def build_chunks():
    """整理出所有要搜尋的片段：每個作品一張卡片＋有 repo 的作品的 README 段落。"""
    chunks = []
    for project in PROJECTS:
        text = card_text(project)
        chunks.append({
            "id": f"card:{project['id']}",
            "project_id": project["id"],
            "kind": "card",
            "title": project["name"],
            "text": text,
            "embed_text": text,
        })

        repo = PROJECT_REPOS.get(project["id"])
        if repo is None:
            continue
        sections = split_sections(clean(fetch_readme(repo)))
        for number, section in enumerate(sections):
            if len(section["text"]) < MIN_CHARS:
                continue
            chunks.append({
                "id": f"readme:{project['id']}:{number}",
                "project_id": project["id"],
                "kind": "readme",
                "title": section["title"],
                "text": section["text"],
                # 加上作品名稱與段落標題，讓「Tech Stack」這種段落也知道是哪個作品
                "embed_text": f"{project['name']}｜{section['title']}\n{section['text']}",
            })
    return chunks


def build_index():
    chunks = build_chunks()
    vectors = embed_many([c["embed_text"] for c in chunks])
    for chunk, vector in zip(chunks, vectors):
        chunk["vector"] = vector
    index = {
        "embed_model": EMBED_MODEL,  # 查詢時要用同一個模型，否則向量不能比
        "built_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "items": chunks,
    }
    INDEX_PATH.write_text(json.dumps(index, ensure_ascii=False), encoding="utf-8")
    return index


if __name__ == "__main__":
    index = build_index()
    items = index["items"]
    print(f"已寫入 {INDEX_PATH.name}：{len(items)} 片（模型 {index['embed_model']}）")
    for item in items:
        print(f"  {item['kind']:6} {item['project_id']:18} {item['title'][:30]}（{len(item['text'])} 字）")
