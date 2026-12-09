"""Agent 評估：逐題執行 eval/cases.json，自動檢查附上的作品與回答內容，輸出通過率。

執行：python3 -m eval.run_eval
"""
import json
import re
import time
from pathlib import Path

from app.agent import ask

CASES_PATH = Path(__file__).resolve().parent / "cases.json"


def check(case, result):
    """回傳沒通過的原因 list；空的代表通過。"""
    problems = []
    got = {s["id"] for s in result["sources"]}
    must = set(case["must_include"])
    allowed = must | set(case["may_include"])
    if not must <= got:
        problems.append(f"少了作品 {sorted(must - got)}")
    if got - allowed:
        problems.append(f"多了不相關的作品 {sorted(got - allowed)}")
    for word in case["answer_contains"]:
        if word not in result["answer"]:
            problems.append(f"回答沒提到「{word}」")
    if re.search(r"https?://", result["answer"]):
        problems.append("回答裡出現網址")
    return problems


def main():
    cases = json.loads(CASES_PATH.read_text(encoding="utf-8"))
    passed = 0
    for case in cases:
        started = time.time()
        result = ask(case["question"])
        seconds = time.time() - started
        problems = check(case, result)
        passed += not problems
        mark = "✅" if not problems else "❌"
        print(f"{mark} [{case['type']}] {case['question']}（{seconds:.1f}s）")
        for problem in problems:
            print(f"     - {problem}")
        if problems:
            print(f"     回答：{result['answer'][:150]}")
    print(f"\n通過 {passed}/{len(cases)}（{passed / len(cases):.0%}）")


if __name__ == "__main__":
    main()
