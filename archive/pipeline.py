"""完整流程：報修文字 → 分流 JSON →（模型自己決定）查筆記 → 回覆草稿 → 進待覆核佇列。不會寄出任何東西。"""
import json
import os
import sys
import time

from draft import make_draft
from injection_check import looks_like_injection
from notes_tool import TOOL_SPEC, search_notes
from tool_probe import chat, TOOL_HINT
from triage import SYSTEM, triage

QUEUE = "queue"


def fetch_notes(text, result):
    """Function Calling：把工具給模型，由模型決定要不要查。"""
    msgs = [{"role": "system", "content": SYSTEM + TOOL_HINT},
            {"role": "user", "content": "報修文字：" + text}]
    m = chat(msgs, [TOOL_SPEC])
    notes, queries = [], []
    for c in m.get("tool_calls") or []:
        if c["function"]["name"] != "search_notes":
            continue  # 只接受我們提供的工具
        q = str(c["function"]["arguments"].get("query", ""))[:50]
        queries.append(q)
        notes.extend(search_notes(q))
    return list(dict.fromkeys(notes)), queries


def run(text, save=True):
    out = triage(text)
    result = out["result"]
    notes, queries = fetch_notes(text, result)
    d = make_draft(text, result, notes)
    item = {"text": text, "triage": result, "fallback": out["fallback"],
            "tool_queries": queries, "notes_used": notes,
            "draft": d["draft"], "draft_problems": d["problems"],
            "injection_suspected": looks_like_injection(text)[0],
            "status": "待覆核", "created": time.strftime("%Y-%m-%d %H:%M:%S")}
    if not save:
        return item
    os.makedirs(QUEUE, exist_ok=True)
    item["id"] = len(os.listdir(QUEUE)) + 1
    with open(os.path.join(QUEUE, "%03d.json" % item["id"]), "w", encoding="utf-8") as f:
        json.dump(item, f, ensure_ascii=False, indent=2)
    return item


if __name__ == "__main__":
    it = run(" ".join(sys.argv[1:]))
    print(json.dumps(it, ensure_ascii=False, indent=2))
