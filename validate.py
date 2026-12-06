FAULT_TYPES = ["充電", "螢幕", "電池", "進水", "無法開機", "外觀", "其他"]
URGENCY = ["高", "中", "低", "待人工判斷"]


def validate(result):
    """檢查模型輸出的 dict。回傳 (是否合法, 問題清單)。"""
    problems = []
    if not isinstance(result, dict):
        return False, ["輸出不是 JSON 物件"]
    for key in ["device", "fault_type", "urgency", "missing_info", "safety_risk"]:
        if key not in result:
            problems.append("缺少欄位：" + key)
    if result.get("fault_type") not in FAULT_TYPES:
        problems.append("fault_type 不在允許清單：" + str(result.get("fault_type")))
    if result.get("urgency") not in URGENCY:
        problems.append("urgency 不在允許清單：" + str(result.get("urgency")))
    if not isinstance(result.get("missing_info"), list):
        problems.append("missing_info 必須是清單")
    if not isinstance(result.get("safety_risk"), bool):
        problems.append("safety_risk 必須是 true 或 false")
    return len(problems) == 0, problems


if __name__ == "__main__":
    samples = [
        {"device": "iPhone 17", "fault_type": "充電", "urgency": "中", "missing_info": ["哪種問題？"], "safety_risk": False},
        {"device": "未提", "fault_type": "螢幕", "urgency": "很急", "missing_info": [], "safety_risk": False},
        {"device": "筆電", "fault_type": "無法開機", "urgency": "高"},
    ]
    for s in samples:
        print(validate(s))

