import json
import os
import uuid
from flask import Flask, jsonify, request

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


def bot_file_path(bot_id):
    if not bot_id:
        return None
    safe_id = "".join(ch for ch in str(bot_id) if ch.isalnum() or ch in ("_", "-"))
    if not safe_id or safe_id in (".", ".."):
        return None
    return os.path.join(DATA_DIR, f"{safe_id}.json")


def save_cfg(data, force_new_id=True):
    current = load_cfg(data.get("bot_id")) if isinstance(data, dict) else dict(EMPTY_CFG)
    merged = dict(EMPTY_CFG)
    merged.update(current if isinstance(current, dict) else {})
    if isinstance(data, dict):
        merged.update(data)

    existing_id = "".join(
        ch for ch in str(merged.get("bot_id") or "") if ch.isalnum() or ch in ("_", "-")
    )
    if force_new_id or not existing_id:
        merged["bot_id"] = uuid.uuid4().hex[:8]
    else:
        merged["bot_id"] = existing_id

    path = bot_file_path(merged["bot_id"])
    if path:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(merged, f, ensure_ascii=False, indent=2)

    with open(CFG_PATH, "w", encoding="utf-8") as f:
        json.dump(merged, f, ensure_ascii=False, indent=2)

    return merged


def load_cfg(bot_id=None):
    target_path = bot_file_path(bot_id) if bot_id else None
    if target_path and os.path.isfile(target_path):
        with open(target_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            merged = dict(EMPTY_CFG)
            merged.update(data if isinstance(data, dict) else {})
            return merged

    if os.path.isfile(CFG_PATH):
        with open(CFG_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
            merged = dict(EMPTY_CFG)
            merged.update(data if isinstance(data, dict) else {})
            return merged

    return dict(EMPTY_CFG)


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
    p = os.path.join(BASE, "index.html")
    if os.path.isfile(p):
        return open(p, encoding="utf-8").read()
    return "ไม่พบไฟล์ index.html", 404


@app.route("/api/config", methods=["GET", "POST"])
def api_cfg():
    base_url = request.host_url.rstrip("/")
    if request.method == "POST":
        data = request.get_json(silent=True) or {}
        cfg = save_cfg(data, force_new_id=True)
        bid = cfg["bot_id"]
        share_url = f"{base_url}/chat/{bid}"
        return jsonify({
            "ok": True,
            "message": f"บันทึกและสร้างลิงก์ใหม่แล้ว! (รหัส: {bid})",
            "config": cfg,
            "bot_id": bid,
            "chat_url": share_url,
            "local_chat_url": share_url,
            "lan_chat_url": share_url,
        })

    bot_id = request.args.get("bot_id")
    cfg = load_cfg(bot_id)
    if cfg.get("bot_id"):
        cfg["chat_url"] = f"{base_url}/chat/{cfg['bot_id']}"
    return jsonify(cfg)


@app.route("/api/reset", methods=["POST"])
def api_reset():
    for path in (CFG_PATH, INFO_PATH):
        if os.path.isfile(path):
            try:
                os.remove(path)
            except Exception:
                pass
    return jsonify({"ok": True, "message": "รีเซ็ตข้อมูลเรียบร้อยแล้ว"})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
