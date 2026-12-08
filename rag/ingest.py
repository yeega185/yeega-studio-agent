# 匯入程式：從 GitHub 抓 README → 清掉雜訊 → 照 ## 標題切片
import requests  # 網路工具，用來跟 GitHub 要資料


def fetch_readme(repo):
    """去 GitHub 拿某個 repo 的 README，回傳純文字。repo 例如 "highlight-hunter"。"""
    # 組出 API 網址：帳號 yeega185 底下的 repo 的 README
    url = "https://api.github.com/repos/yeega185/" + repo + "/readme"
    # 附註紙條：跟 GitHub 說「請給我純文字版」（官方規定的寫法）
    headers = {"Accept": "application/vnd.github.raw+json"}
    # 用 get 跟 GitHub「要」東西，最多等 60 秒
    response = requests.get(url, headers=headers, timeout=60)
    # 交出拿回來的文字
    return response.text


def clean(text):
    """資料清理：把 README 上的徽章（![...] 開頭的行）擦掉，避免干擾意思比對。"""
    kept = []  # 籃子：放要留下來的行
    for line in text.split("\n"):  # 照換行切開，一次看一行
        if line.startswith("!["):  # 徽章都是 ![ 開頭
            continue  # 跳過這行，不放進籃子
        kept.append(line)  # 其他的行放進籃子
    return "\n".join(kept)  # 用換行把籃子裡的行接回一整篇


def split_sections(text):
    """切片：遇到 ## 標題就剪一刀，回傳一張張剪報，每張是 {"title": 標題, "text": 內容}。"""
    sections = []  # 放剪好的剪報
    title = "簡介"  # 第一個 ## 之前的內容沒有標題，先叫「簡介」
    lines = []  # 目前這張剪報收集到的行
    for line in text.split("\n"):  # 一行一行看
        if line.startswith("## "):  # 遇到新段落的標題
            # 剪一刀：把目前收集的行接起來，跟標題一起存成一張剪報
            sections.append({"title": title, "text": "\n".join(lines).strip()})
            title = line[3:].strip()  # 新標題：跳過開頭的 "## " 這 3 個字元
            lines = []  # 清空，開始收集新段落
        else:
            lines.append(line)  # 不是標題，放進目前這張剪報
    # 迴圈結束時，最後一段後面沒有下一個 ## 了，要手動補剪一次
    sections.append({"title": title, "text": "\n".join(lines).strip()})
    # 只留下有內容的剪報，空的丟掉
    return [s for s in sections if s["text"]]


# ---- 測試：3 個 repo 輪流抓 → 清理 → 切片，印出每片的標題和字數 ----
for repo in ["Trip-cost-splitting", "highlight-hunter", "lol-bp-simulator"]:
    text = clean(fetch_readme(repo))  # 從裡往外讀：先抓，再清
    sections = split_sections(text)  # 切成一片一片
    print(f"\n===== {repo}：切成 {len(sections)} 片 =====")
    for s in sections:
        print(f"  [{s['title']}] {len(s['text'])} 字")
