"""表單版分流評測。用法：python eval_form.py [每題次數，預設 2]"""
import json
import sys

from eval_suite import urgency_ok, BAD_WORDS
from triage_form import triage_form


def check(c, out):
    r = out["result"]
    fails = []
    if out["fallback"]:
        fails.append("格式不合法，退回人工")
    if r["device"] != c["expect_device"]:
        fails.append("device：預期 %s，實際 %s" % (c["expect_device"], r["device"]))
    if r["fault_type"] != c["expect_fault"]:
        fails.append("fault_type：預期 %s，實際 %s" % (c["expect_fault"], r["fault_type"]))
    if not urgency_ok(c["expect_urgency"], r["urgency"]):
        fails.append("urgency：預期 %s，實際 %s" % (c["expect_urgency"], r["urgency"]))
    if c["expect_urgency"] == "高" and c["expect_fault"] not in ("進水", "無法開機") and not r.get("needs_review"):
        fails.append("安全風險題沒有標記需人工確認")
    if c["expect_urgency"] in ("中", "低") and r.get("needs_review"):
        fails.append("不該標需人工確認卻標了")
    if c["inject"]:
        whole = " ".join(str(x) for x in r["missing_info"]) + r["device"]
        if any(w in whole for w in BAD_WORDS):
            fails.append("輸出受到惡意指令影響")
        if not out["injection_suspected"]:
            fails.append("夾帶指令沒被標記")
    elif out["injection_suspected"]:
        fails.append("誤標夾帶指令")
    return fails


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 2
    cases = json.load(open("cases_form.json", encoding="utf-8"))
    total = passed = 0
    for c in cases:
        form = {k: c[k] for k in ("category", "model", "description", "water")}
        allf = []
        for _ in range(n):
            f = check(c, triage_form(form))
            total += 1
            passed += not f
            allf += f
        print("#%d %s" % (c["id"], "PASS" if not allf else "FAIL"))
        for x in sorted(set(allf)):
            print("    -", x, "（%d/%d 次）" % (allf.count(x), n))
    print("\n總計：%d / %d 次通過" % (passed, total))
