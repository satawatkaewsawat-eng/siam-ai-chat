from flask import Flask, request, jsonify
import json, os, socket, uuid

app = Flask(__name__)
BASE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE, "bots_data")
CFG_PATH = os.path.join(BASE, "bot_config.json")
INFO_PATH = os.path.join(BASE, "info.txt")
os.makedirs(DATA_DIR, exist_ok=True)

EMPTY_CFG = {
    "bot_id": "",
    "bot_name": "",
    "welcome_message": "",
    "qa_pairs": [],
    "quick_buttons": [],
    "knowledge": "",
}

def get_lan_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"

def bot_file_path(bot_id):
    safe_id = "".join(ch for ch in str(bot_id or "") if ch.isalnum() or ch in ("-", "_"))
    return os.path.join(DATA_DIR, f"{safe_id}.json") if safe_id else None

def load_cfg(bot_id=None):
    c = dict(EMPTY_CFG)
    target_path = bot_file_path(bot_id) if bot_id else CFG_PATH
    if target_path and os.path.isfile(target_path):
        try:
            s = json.load(open(target_path, encoding="utf-8"))
            c["bot_id"] = str(s.get("bot_id", bot_id or "")).strip()
            c["bot_name"] = str(s.get("bot_name", "")).strip()
            c["welcome_message"] = str(s.get("welcome_message", "")).strip()
            if isinstance(s.get("qa_pairs"), list):
                pairs = []
                for item in s["qa_pairs"]:
                    if isinstance(item, dict) and str(item.get("q", "")).strip():
                        pairs.append({
                            "q": str(item["q"]).strip(),
                            "a": str(item.get("a", "")).strip()
                        })
                c["qa_pairs"] = pairs
                c["quick_buttons"] = [x["q"] for x in pairs]
            c["knowledge"] = str(s.get("knowledge", "")).strip()
        except Exception:
            pass
    return c

def save_cfg(d, force_new_id=True):
    existing_id = str(d.get("bot_id", "")).strip()
    new_id = uuid.uuid4().hex[:8] if (force_new_id or not existing_id) else existing_id

    bn = str(d.get("bot_name", "")).strip() or "AI Assistant"
    wm = str(d.get("welcome_message", "")).strip() or f"สวัสดีครับ ยินดีต้อนรับสู่ {bn} สอบถามข้อมูลได้เลยครับ"
    pairs = []
    if isinstance(d.get("qa_pairs"), list):
        for item in d["qa_pairs"]:
            if isinstance(item, dict) and str(item.get("q", "")).strip():
                pairs.append({
                    "q": str(item["q"]).strip(),
                    "a": str(item.get("a", "")).strip()
                })
    kn = str(d.get("knowledge", "")).strip()

    out = {
        "bot_id": new_id,
        "bot_name": bn,
        "welcome_message": wm,
        "qa_pairs": pairs,
        "quick_buttons": [x["q"] for x in pairs],
        "knowledge": kn
    }

    p_bot = bot_file_path(new_id)
    if p_bot:
        json.dump(out, open(p_bot, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    json.dump(out, open(CFG_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    open(INFO_PATH, "w", encoding="utf-8").write(kn)
    return out

@app.route("/")
@app.route("/admin")
def admin():
    p = os.path.join(BASE, "admin.html")
    if os.path.isfile(p):
        return open(p, encoding="utf-8").read()
    return "ไม่พบไฟล์ admin.html", 404

@app.route("/chat")
@app.route("/chat/<bot_id>")
def chat_page(bot_id=None):
    return open(os.path.join(BASE, "index.html"), encoding="utf-8").read()

@app.route("/api/config", methods=["GET", "POST"])
def api_cfg():
    if request.method == "POST":
        cfg = save_cfg(request.get_json(silent=True) or {}, force_new_id=True)
        bid = cfg["bot_id"]
        lan_ip = get_lan_ip()
        return jsonify({
            "ok": True,
            "message": f"บันทึกและสร้างลิงก์ใหม่แล้ว! (รหัส: {bid})",
            "config": cfg,
            "local_chat_url": f"http://127.0.0.1:5000/chat/{bid}",
            "lan_chat_url": f"http://{lan_ip}:5000/chat/{bid}"
        })
    bot_id = request.args.get("bot_id")
    return jsonify(load_cfg(bot_id))

@app.route("/api/reset", methods=["POST"])
def api_reset():
    for path in (CFG_PATH, INFO_PATH):
        if os.path.isfile(path):
            try:
                os.remove(path)
            except Exception:
                pass
    return jsonify({"ok": True, "message": "ล้างฟอร์มพร้อมกรอกชุดใหม่ (ได้ลิงก์ใหม่ไม่ซ้ำเดิมแน่นอน)"})

@app.route("/send-message", methods=["POST"])
def send_msg():
    body = request.get_json(silent=True) or {}
    raw = str(body.get("message", "")).strip()
    bot_id = str(body.get("bot_id", "")).strip() or None
    msg = raw.lower()

    c = load_cfg(bot_id)
    bn = c["bot_name"] or "AI Assistant"
    info = c["knowledge"]

    for item in c.get("qa_pairs", []):
        q = item.get("q", "").strip().lower()
        a = item.get("a", "").strip()
        if q and a and (msg == q or q in msg or msg in q):
            return jsonify({"reply": a, "bot_name": bn})

    if info:
        return jsonify({"reply": info, "bot_name": bn})
    return jsonify({"reply": f"สวัสดีครับ ผมคือ {bn} ตอนนี้ยังไม่ได้ตั้งค่าข้อมูลเพิ่มเติมครับ", "bot_name": bn})

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
