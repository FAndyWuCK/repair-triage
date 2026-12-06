"""維修筆記查詢工具：給模型用的 search_notes（沿用作品 1 的向量檢索，門檻 0.45）。"""
import json
import math
import urllib.request

EMBED_URL = "http://127.0.0.1:11434/api/embed"
THRESHOLD = 0.45
TOP_K = 3


def _post(data):
    req = urllib.request.Request(
        EMBED_URL, data=json.dumps(data).encode("utf-8"),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read().decode("utf-8"))


def _cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    return dot / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))


with open("notes.txt", encoding="utf-8") as f:
    NOTES = [line.strip() for line in f if line.strip()]
VECTORS = _post({"model": "bge-m3", "input": NOTES})["embeddings"]


CATEGORY_WORDS = ["手機", "筆電", "桌機", "平板"]


def note_category(note):
    """筆記屬於哪一類裝置：開頭 8 個字內出現類別詞；iPhone 開頭算手機；都沒有就是通用筆記（None）。"""
    head = note[:8]
    for w in CATEGORY_WORDS:
        if w in head:
            return w
    if head.startswith("iPhone"):
        return "手機"
    return None


def search_notes(query, category=None):
    """回傳最相關、且分數 >= 門檻的筆記（最多 TOP_K 條）。查不到回傳空清單。
    給了 category 時，只留「同類裝置」或「通用」的筆記（類別是其他、平板時，只剩通用筆記）。"""
    q = _post({"model": "bge-m3", "input": query})["embeddings"][0]
    scored = sorted(((_cosine(q, v), n) for v, n in zip(VECTORS, NOTES)), reverse=True)
    if category is not None:
        scored = [(s, n) for s, n in scored if note_category(n) in (None, category)]
    return [n for s, n in scored[:TOP_K] if s >= THRESHOLD]


TOOL_SPEC = {
    "type": "function",
    "function": {
        "name": "search_notes",
        "description": "查詢內部維修筆記。只有故障需要參考維修經驗時才呼叫"
                       "（例如進水、無法開機、充電異常、電池問題）。"
                       "外觀刮傷、資訊太少、與報修無關的詢問不要呼叫。",
        "parameters": {
            "type": "object",
            "properties": {"query": {"type": "string", "description": "搜尋用的短句，例如「手機進水」"}},
            "required": ["query"],
        },
    },
}

if __name__ == "__main__":
    print(len(NOTES), "條筆記")
    for q in ["手機進水", "筆電開不了機", "今天天氣"]:
        print(q, "->", search_notes(q))
