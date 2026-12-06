"""人工覆核：列出待覆核、核准、退回、改寫。核准只會把草稿存到 outbox/，不會寄出。
用法：python review.py list | show N | approve N | reject N | edit N "新草稿"
"""
import json
import os
import sys

QUEUE, OUTBOX = "queue", "outbox"


def path(n):
    return os.path.join(QUEUE, "%03d.json" % int(n))


def load(n):
    with open(path(n), encoding="utf-8") as f:
        return json.load(f)


def save(item):
    with open(path(item["id"]), "w", encoding="utf-8") as f:
        json.dump(item, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "list"
    if cmd == "list":
        for fn in sorted(os.listdir(QUEUE)) if os.path.isdir(QUEUE) else []:
            it = load(fn[:3])
            r = it["triage"]
            print("#%d [%s] %s / %s / %s%s%s | %s" % (
                it["id"], it["status"], r["device"], r["fault_type"], r["urgency"],
                " ⚠需確認安全風險" if r.get("needs_review") else "",
                " 🚩疑似夾帶指令" if it.get("injection_suspected") else "", it["text"][:24]))
    elif cmd == "show":
        it = load(sys.argv[2])
        print(json.dumps(it, ensure_ascii=False, indent=2))
    elif cmd in ("approve", "reject", "edit"):
        it = load(sys.argv[2])
        if cmd == "edit":
            it["draft"] = sys.argv[3]
            it["status"] = "已改寫待覆核"
        elif cmd == "reject":
            it["status"] = "已退回"
        else:
            if it["draft_problems"]:
                print("這份草稿沒通過程式檢查，請先 edit 改寫再核准：", it["draft_problems"])
                sys.exit(1)
            it["status"] = "已核准（未寄出）"
            os.makedirs(OUTBOX, exist_ok=True)
            with open(os.path.join(OUTBOX, "%03d.txt" % it["id"]), "w", encoding="utf-8") as f:
                f.write(it["draft"])
        save(it)
        print("已更新 #%d：%s" % (it["id"], it["status"]))
