"""維修人員確認分流結果。不會寄出任何東西。
用法：python review_form.py list | show N | confirm N | fix N 欄位 新值
可修正的欄位：device、fault_type、urgency（fault_type、urgency 只接受允許清單的值）
"""
import json
import os
import sys

from pipeline_form import queue_dir
from validate import FAULT_TYPES, URGENCY

ORDER = {"高": 0, "待人工判斷": 1, "中": 2, "低": 3}


def path(n):
    return os.path.join(queue_dir(), "%03d.json" % int(n))


def load(n):
    with open(path(n), encoding="utf-8") as f:
        return json.load(f)


def save(item):
    with open(path(item["id"]), "w", encoding="utf-8") as f:
        json.dump(item, f, ensure_ascii=False, indent=2)


def flags(it):
    r = it["result"]
    s = ""
    if r.get("needs_review"):
        s += " ⚠安全風險待確認"
    if it["injection_suspected"]:
        s += " 🚩症狀描述疑似夾帶指令，請以原文為準"
    if it["fallback"]:
        s += " ❗模型輸出不合法，請人工判斷"
    return s


def show_line(it):
    r = it["result"]
    return "#%d [%s] %s｜%s｜緊急度 %s%s｜%s" % (
        it["id"], it["status"], r["device"], r["fault_type"], r["urgency"], flags(it),
        it["form"]["description"][:20])


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "list"
    d = queue_dir()
    if cmd == "list":
        items = [load(fn[:3]) for fn in sorted(os.listdir(d))] if os.path.isdir(d) else []
        items.sort(key=lambda it: (it["status"] != "待確認", ORDER.get(it["result"]["urgency"], 9), it["id"]))
        for it in items:
            print(show_line(it))
    elif cmd == "show":
        it = load(sys.argv[2])
        print(show_line(it))
        print("表單：", json.dumps(it["form"], ensure_ascii=False))
        print("補問清單：", it["result"]["missing_info"])
        print("參考筆記（模型查到的，僅供參考）：", it["reference_notes"] or "無")
        if it["corrections"]:
            print("人員修正紀錄：", json.dumps(it["corrections"], ensure_ascii=False))
    elif cmd == "confirm":
        it = load(sys.argv[2])
        it["status"] = "已確認"
        save(it)
        print("已確認 #%d" % it["id"])
    elif cmd == "fix":
        it = load(sys.argv[2])
        field, value = sys.argv[3], sys.argv[4]
        allowed = {"fault_type": FAULT_TYPES, "urgency": URGENCY}
        if field not in ("device", "fault_type", "urgency"):
            sys.exit("只能修正 device、fault_type、urgency")
        if field in allowed and value not in allowed[field]:
            sys.exit("%s 只接受：%s" % (field, "、".join(allowed[field])))
        it["corrections"].append({"field": field, "from": it["result"][field], "to": value})
        it["result"][field] = value
        it["status"] = "已修正並確認"
        save(it)
        print("已修正 #%d：%s %s → %s" % (it["id"], field, it["corrections"][-1]["from"], value))
