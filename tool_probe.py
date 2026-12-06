"""實驗：只看模型「會不會呼叫 search_notes」，不改正式分流流程。
用法：python tool_probe.py [題庫檔...]
"""
import json
import sys
import urllib.request

from notes_tool import TOOL_SPEC, search_notes
from triage import SYSTEM, load_cases, MODEL, URL


TOOL_HINT = "你可以先呼叫 search_notes 查維修筆記；故障需要參考維修經驗時（進水、無法開機、充電異常、電池問題、安全風險）先查，再輸出最後的 JSON。外觀刮傷、資訊太少、與報修無關的詢問不要查。"


def chat(messages, tools=None):
    body = {"model": MODEL, "stream": False, "think": False, "messages": messages}
    if tools:
        body["tools"] = tools
    req = urllib.request.Request(URL, data=json.dumps(body).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read().decode("utf-8"))["message"]


def probe(text):
    msgs = [{"role": "system", "content": SYSTEM + TOOL_HINT},
            {"role": "user", "content": "報修文字：" + text}]
    m = chat(msgs, [TOOL_SPEC])
    calls = m.get("tool_calls") or []
    return [c["function"]["name"] + ":" + json.dumps(c["function"]["arguments"], ensure_ascii=False)
            for c in calls]


if __name__ == "__main__":
    files = sys.argv[1:] or ["cases.md", "cases_holdout.md", "cases_safety.md"]
    called = 0
    total = 0
    for fn in files:
        for c in load_cases(fn):
            r = probe(c["text"])
            total += 1
            called += bool(r)
            print("#%d %s %s | %s" % (c["id"], "呼叫" if r else "不呼叫", c["fault_type"], c["text"][:28]))
            for x in r:
                print("      ", x)
    print("\n共 %d 題，呼叫工具 %d 題" % (total, called))
