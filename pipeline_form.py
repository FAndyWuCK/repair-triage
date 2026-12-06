"""表單版流程：工單表單 → 分流 →（模型自己決定）查筆記 → 進待確認佇列。不寄出任何東西。"""
import json
import os
import time

from notes_tool import TOOL_SPEC, search_notes
from tool_probe import chat, TOOL_HINT
from triage import SYSTEM
from triage_form import triage_form, form_to_text


def queue_dir():
    return os.environ.get("REVIEW_QUEUE", "queue_form")


def fetch_notes(form):
    """Function Calling：模型自己決定要不要查筆記。查到的只當『參考』，不當建議。"""
    msgs = [{"role": "system", "content": SYSTEM + TOOL_HINT},
            {"role": "user", "content": form_to_text(form)}]
    try:
        m = chat(msgs, [TOOL_SPEC])
    except Exception:
        return [], []
    notes, queries = [], []
    for c in m.get("tool_calls") or []:
        if c["function"]["name"] != "search_notes":
            continue  # 只接受我們提供的工具
        q = str(c["function"]["arguments"].get("query", ""))[:50]
        queries.append(q)
        notes.extend(search_notes(q, form["category"]))
    return list(dict.fromkeys(notes)), queries


def must_search(result):
    """程式規則：進水或有安全風險的案件，一定要查筆記，不靠模型決定。"""
    return result["fault_type"] == "進水" or bool(result.get("needs_review"))


def forced_search(form, result):
    queries = [form["category"] + result["fault_type"], form["description"][:40]]
    notes = []
    for q in queries:
        notes.extend(search_notes(q, form["category"]))
    return list(dict.fromkeys(notes)), queries


def run(form):
    out = triage_form(form)
    notes, queries = fetch_notes(form)
    source = "模型決定" if queries else "未查"
    if not queries and must_search(out["result"]):
        notes, queries = forced_search(form, out["result"])
        source = "程式強制"
    d = queue_dir()
    os.makedirs(d, exist_ok=True)
    item = {"id": len(os.listdir(d)) + 1, "form": form,
            "model_result": out["result"], "result": dict(out["result"]),
            "fallback": out["fallback"], "injection_suspected": out["injection_suspected"],
            "tool_queries": queries, "reference_notes": notes, "search_source": source,
            "status": "待確認", "corrections": [],
            "created": time.strftime("%Y-%m-%d %H:%M:%S")}
    with open(os.path.join(d, "%03d.json" % item["id"]), "w", encoding="utf-8") as f:
        json.dump(item, f, ensure_ascii=False, indent=2)
    return item
