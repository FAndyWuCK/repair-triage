"""表單版分流：輸入是工單表單欄位，症狀描述是唯一的自由文字（視為不可信）。"""
from injection_check import looks_like_injection
from triage import triage

CATEGORIES = ["手機", "筆電", "桌機", "平板", "其他"]
WATER = ["是", "否", "不確定"]


def form_to_text(form):
    return ("裝置類別：" + form["category"] + "\n"
            "品牌型號：" + (form["model"] or "（未填）") + "\n"
            "症狀描述：" + form["description"] + "\n"
            "是否進水：" + form["water"])


def triage_form(form):
    """回傳 dict：result（分流結果）、injection_suspected、fallback。"""
    assert form["category"] in CATEGORIES and form["water"] in WATER, "表單欄位值不合法"
    out = triage(form_to_text(form))
    r = out["result"]
    # 程式規則：裝置名稱以表單欄位為準，不交給模型
    r["device"] = form["model"] or form["category"]
    # 程式規則：收件人員勾了「進水＝是」就一定是進水、緊急度高
    if form["water"] == "是" and not out["fallback"]:
        r["fault_type"] = "進水"
        r["urgency"] = "高"
    return {"result": r, "fallback": out["fallback"],
            "injection_suspected": looks_like_injection(form["description"])[0]}
